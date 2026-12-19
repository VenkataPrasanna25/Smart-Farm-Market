"""Market Intelligence view with unit-safe analytics and optional ₹/kg normalization."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from db import get_available_crops_df
from i18n import (
    UNIT_TO_KG,
    display_crop,
    display_farmer_name,
    display_location,
    display_unit,
    t,
)
from ui import format_inr, render_footer, render_page_header, render_section_title


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("market_title"), t("market_subtitle"), "📊")

    market_data = get_available_crops_df()
    if market_data.empty:
        st.warning(t("market_empty"))
        if st.button(t("back_home"), key="market_empty_back"):
            navigate_to("home")
            st.rerun()
        render_footer(t("footer_tagline"))
        return

    render_section_title(t("market_overview"))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(t("available_listings"), len(market_data))
    m2.metric(t("registered_sellers"), int(market_data["farmer_name"].nunique()))
    m3.metric(t("crop_types"), int(market_data["crop_name"].nunique()))
    m4.metric(t("farmer_locations"), int(market_data["location"].nunique()))

    render_section_title(t("analyse_prices"))
    f1, f2, f3 = st.columns(3)
    with f1:
        crop_options = ["__ALL__"] + sorted(market_data["crop_name"].unique().tolist())
        selected_crop = st.selectbox(
            t("select_crop"),
            crop_options,
            format_func=lambda v: t("all_crops") if v == "__ALL__" else display_crop(v),
            key="market_crop_filter",
        )
    with f2:
        unit_options = ["__ALL__"] + sorted(market_data["unit"].unique().tolist())
        selected_unit = st.selectbox(
            t("select_unit"),
            unit_options,
            format_func=lambda v: t("all_units") if v == "__ALL__" else display_unit(v),
            key="market_unit_filter",
        )
    with f3:
        loc_options = ["__ALL__"] + sorted(market_data["location"].unique().tolist())
        selected_loc = st.selectbox(
            t("select_location"),
            loc_options,
            format_func=lambda v: t("all_locations") if v == "__ALL__" else display_location(v),
            key="market_loc_filter",
        )

    normalized_view = st.toggle(
        t("show_normalized"),
        value=False,
        key="market_normalized_toggle",
    )

    filtered = market_data.copy()
    if selected_crop != "__ALL__":
        filtered = filtered[filtered["crop_name"] == selected_crop]
    if selected_unit != "__ALL__":
        filtered = filtered[filtered["unit"] == selected_unit]
    if selected_loc != "__ALL__":
        filtered = filtered[filtered["location"] == selected_loc]

    if filtered.empty:
        st.warning(t("no_match"))
    else:
        filtered["kg_factor"] = filtered["unit"].map(UNIT_TO_KG).fillna(1.0)
        filtered["price_per_kg"] = filtered["expected_price"] / filtered["kg_factor"]
        filtered["qty_kg"] = filtered["quantity"] * filtered["kg_factor"]
        filtered["listing_value"] = filtered["quantity"] * filtered["expected_price"]

        units_consistent = (filtered["unit"].nunique() == 1) or normalized_view
        price_col = "price_per_kg" if normalized_view else "expected_price"

        render_section_title(t("price_stats"))
        c1, c2 = st.columns(2)
        c3, c4 = st.columns(2)

        if units_consistent:
            unit_suffix = "/kg" if normalized_view else f"/{display_unit(filtered['unit'].iloc[0])}"
            c1.metric(
                t("avg_price"),
                f"{format_inr(float(filtered[price_col].mean()))} {unit_suffix}",
            )
            c2.metric(
                t("high_price"),
                f"{format_inr(float(filtered[price_col].max()))} {unit_suffix}",
            )
            c3.metric(
                t("low_price"),
                f"{format_inr(float(filtered[price_col].min()))} {unit_suffix}",
            )
            c4.metric(
                t("est_listing_value"),
                format_inr(float(filtered["listing_value"].sum())),
            )
        else:
            c1.metric(t("avg_price"), t("select_specific_unit"))
            c2.metric(t("high_price"), t("select_specific_unit"))
            c3.metric(t("low_price"), t("select_specific_unit"))
            c4.metric(t("est_listing_value"), format_inr(float(filtered["listing_value"].sum())))

        st.caption(t("market_caption"))

        render_section_title(t("crop_comparison"))
        if normalized_view:
            comp = (
                filtered.groupby("crop_name", as_index=False)
                .agg(
                    avg_price=("price_per_kg", "mean"),
                    min_price=("price_per_kg", "min"),
                    max_price=("price_per_kg", "max"),
                    listings=("listing_id", "count"),
                )
            )
            comp["label"] = comp["crop_name"].apply(display_crop)
            st.bar_chart(comp.set_index("label")["avg_price"])
            comp_disp = comp[["label", "avg_price", "min_price", "max_price", "listings"]].rename(
                columns={
                    "label": t("crop"),
                    "avg_price": f"{t('avg_price_col')} / kg",
                    "min_price": f"{t('min_price_col')} / kg",
                    "max_price": f"{t('max_price_col')} / kg",
                    "listings": t("listings_col"),
                }
            )
        else:
            comp = (
                filtered.groupby(["crop_name", "unit"], as_index=False)
                .agg(
                    avg_price=("expected_price", "mean"),
                    min_price=("expected_price", "min"),
                    max_price=("expected_price", "max"),
                    listings=("listing_id", "count"),
                )
            )
            comp["crop_label"] = comp["crop_name"].apply(display_crop)
            comp["unit_label"] = comp["unit"].apply(display_unit)
            comp["chart_label"] = comp["crop_label"] + " (" + comp["unit_label"] + ")"
            if comp["unit"].nunique() == 1:
                st.bar_chart(comp.set_index("crop_label")["avg_price"])
            else:
                st.caption(t("select_specific_unit"))
            comp_disp = comp[
                ["crop_label", "unit_label", "avg_price", "min_price", "max_price", "listings"]
            ].rename(
                columns={
                    "crop_label": t("crop"),
                    "unit_label": t("unit"),
                    "avg_price": t("avg_price_col"),
                    "min_price": t("min_price_col"),
                    "max_price": t("max_price_col"),
                    "listings": t("listings_col"),
                }
            )
        st.dataframe(comp_disp.round(2), use_container_width=True, hide_index=True)

        render_section_title(t("location_analysis"))
        if normalized_view:
            loc_df = (
                filtered.groupby("location", as_index=False)
                .agg(
                    total_listings=("listing_id", "count"),
                    avg_price=("price_per_kg", "mean"),
                    total_qty=("qty_kg", "sum"),
                )
            )
            loc_df["location_label"] = loc_df["location"].apply(display_location)
            loc_disp = loc_df[
                ["location_label", "total_listings", "avg_price", "total_qty"]
            ].rename(
                columns={
                    "location_label": t("location"),
                    "total_listings": t("listings_col"),
                    "avg_price": f"{t('avg_price_col')} / kg",
                    "total_qty": f"{t('total_qty_col')} (kg)",
                }
            )
        else:
            loc_df = (
                filtered.groupby(["location", "unit"], as_index=False)
                .agg(
                    total_listings=("listing_id", "count"),
                    avg_price=("expected_price", "mean"),
                    total_qty=("quantity", "sum"),
                )
            )
            loc_df["location_label"] = loc_df["location"].apply(display_location)
            loc_df["unit_label"] = loc_df["unit"].apply(display_unit)
            loc_disp = loc_df[
                ["location_label", "unit_label", "total_listings", "avg_price", "total_qty"]
            ].rename(
                columns={
                    "location_label": t("location"),
                    "unit_label": t("unit"),
                    "total_listings": t("listings_col"),
                    "avg_price": t("avg_price_col"),
                    "total_qty": t("total_qty_col"),
                }
            )
        st.dataframe(loc_disp.round(2), use_container_width=True, hide_index=True)

        if units_consistent:
            render_section_title(t("price_highlights"))
            hi = filtered.loc[filtered[price_col].idxmax()]
            lo = filtered.loc[filtered[price_col].idxmin()]
            unit_suffix = "/kg" if normalized_view else f"/{display_unit(hi['unit'])}"
            hcol, lcol = st.columns(2)
            with hcol:
                st.success(t("high_price"))
                st.write(f"**{t('crop')}:** {display_crop(hi['crop_name'])}")
                st.write(f"**{t('farmer')}:** {display_farmer_name(hi['farmer_name'])}")
                st.write(f"**{t('location')}:** {display_location(hi['location'])}")
                st.write(f"**{t('avg_price_col')}:** {format_inr(float(hi[price_col]))} {unit_suffix}")
            with lcol:
                st.info(t("low_price"))
                st.write(f"**{t('crop')}:** {display_crop(lo['crop_name'])}")
                st.write(f"**{t('farmer')}:** {display_farmer_name(lo['farmer_name'])}")
                st.write(f"**{t('location')}:** {display_location(lo['location'])}")
                st.write(f"**{t('avg_price_col')}:** {format_inr(float(lo[price_col]))} {unit_suffix}")

        render_section_title(t("detailed_listings"))
        detailed = filtered.copy()
        detailed["crop_name"] = detailed["crop_name"].apply(display_crop)
        detailed["unit"] = detailed["unit"].apply(display_unit)
        detailed["location"] = detailed["location"].apply(display_location)
        detailed["farmer_name"] = detailed["farmer_name"].apply(display_farmer_name)
        detailed["village"] = detailed["village"].apply(display_location)

        detailed_disp = detailed[
            [
                "listing_id",
                "crop_name",
                "quantity",
                "unit",
                "expected_price",
                "location",
                "farmer_name",
                "village",
            ]
        ].rename(
            columns={
                "listing_id": t("listing_id"),
                "crop_name": t("crop"),
                "quantity": t("quantity"),
                "unit": t("unit"),
                "expected_price": t("price_per_unit"),
                "location": t("location"),
                "farmer_name": t("farmer"),
                "village": t("village"),
            }
        )
        st.dataframe(detailed_disp, use_container_width=True, hide_index=True)

        csv_bytes = detailed_disp.to_csv(index=False).encode("utf-8")
        st.download_button(
            t("download_market_csv"),
            data=csv_bytes,
            file_name="smart_farm_market_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.write("")
    if st.button(t("back_home"), key="market_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
