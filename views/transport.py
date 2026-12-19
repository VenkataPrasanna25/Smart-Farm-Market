"""Transport & net-return calculator supporting units, trips, and optional packaging."""

from __future__ import annotations

import math
from typing import Callable

import streamlit as st

from db import get_available_crops_df
from i18n import (
    BAG_CATALOG,
    UNIT_PRICE_STEP,
    UNIT_TO_KG,
    UNITS,
    display_bag,
    display_crop,
    display_location,
    display_unit,
    t,
)
from ui import format_inr, render_footer, render_page_header


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("transport_title"), t("transport_subtitle"), "🚚")
    st.info(t("transport_info"))

    listings_df = get_available_crops_df()
    prefill_options: list[int | None] = [None]
    prefill_labels: dict[int | None, str] = {None: t("manual_entry")}
    if not listings_df.empty:
        for row in listings_df.itertuples(index=False):
            lid = int(row.listing_id)
            prefill_options.append(lid)
            prefill_labels[lid] = (
                f"#{lid} — {display_crop(row.crop_name)} "
                f"({row.remaining_qty:g} {display_unit(row.unit)} @ "
                f"₹{row.expected_price:g}/{display_unit(row.unit)}, "
                f"{display_location(row.location)})"
            )

    chosen_lid = st.selectbox(
        t("prefill_listing"),
        prefill_options,
        format_func=lambda lid: prefill_labels[lid],
        key="transport_prefill_listing",
    )

    default_qty = 100.0
    default_price = 30.0
    default_unit = "Kg"
    if chosen_lid is not None and not listings_df.empty:
        picked = listings_df[listings_df["listing_id"] == chosen_lid].iloc[0]
        default_qty = float(picked["remaining_qty"] or picked["quantity"])
        default_price = float(picked["expected_price"])
        if picked["unit"] in UNITS:
            default_unit = str(picked["unit"])

    # Prefix keys with chosen listing so switching listings refreshes defaults cleanly.
    suffix = str(chosen_lid) if chosen_lid is not None else "manual"

    st.markdown(f"### 📦 {t('crop_details')}")
    selected_unit = st.selectbox(
        t("quantity_unit"),
        UNITS,
        index=UNITS.index(default_unit),
        format_func=display_unit,
        key=f"transport_unit_{suffix}",
    )

    col1, col2 = st.columns(2)
    with col1:
        crop_quantity = st.number_input(
            f"{t('crop_qty_label')} ({display_unit(selected_unit)})",
            min_value=0.0,
            value=default_qty,
            step=10.0 if selected_unit == "Kg" else 1.0,
            key=f"transport_qty_{suffix}_{selected_unit}",
        )
    with col2:
        crop_price = st.number_input(
            t("expected_price_label", unit=display_unit(selected_unit)),
            min_value=0.0,
            value=default_price,
            step=UNIT_PRICE_STEP.get(selected_unit, 1.0),
            key=f"transport_price_{suffix}_{selected_unit}",
        )

    st.markdown(f"### 🚛 {t('transport_details')}")
    col3, col4 = st.columns(2)
    with col3:
        distance = st.number_input(
            t("distance_km"), min_value=0.0, value=20.0, step=1.0, key="transport_distance"
        )
        vehicle_capacity_kg = st.number_input(
            t("vehicle_capacity_kg"),
            min_value=0.0,
            value=0.0,
            step=100.0,
            key="transport_vehicle_cap",
        )
    with col4:
        transport_rate = st.number_input(
            t("rate_per_km"), min_value=0.0, value=20.0, step=1.0, key="transport_rate"
        )
        trip_mode = st.radio(
            t("journey_type"),
            ["one_way", "round_trip"],
            format_func=t,
            horizontal=True,
            key="transport_trip_mode",
        )

    include_pack = st.checkbox(t("include_packaging"), value=False, key="transport_inc_pack")
    qty_kg = crop_quantity * UNIT_TO_KG.get(selected_unit, 1.0)
    packaging_cost = 0.0
    if include_pack:
        bag_keys = list(BAG_CATALOG.keys())
        bag_key = st.selectbox(
            t("select_packaging"),
            bag_keys,
            format_func=lambda k: display_bag(k, count=2),
            key="transport_bag_type",
        )
        bag_meta = BAG_CATALOG[bag_key]
        bag_cap = float(bag_meta["capacity"])  # type: ignore[arg-type]
        bag_price = float(bag_meta["price"])  # type: ignore[arg-type]
        bags_needed = math.ceil(qty_kg / bag_cap) if qty_kg > 0 else 0
        packaging_cost = bags_needed * bag_price

    if qty_kg <= 0:
        trips_needed = 0
    elif vehicle_capacity_kg > 0:
        trips_needed = math.ceil(qty_kg / vehicle_capacity_kg)
    else:
        trips_needed = 1

    distance_multiplier = 2 if trip_mode == "round_trip" else 1
    total_distance = distance * distance_multiplier * trips_needed
    transport_cost = total_distance * transport_rate
    gross_value = crop_quantity * crop_price
    total_expenses = transport_cost + packaging_cost
    net_amount = gross_value - total_expenses
    cost_per_kg = transport_cost / qty_kg if qty_kg > 0 else 0.0

    st.divider()
    st.markdown(f"### 📊 {t('transport_summary')}")
    s1, s2 = st.columns(2)
    s3, s4 = st.columns(2)
    s1.metric(t("trips_needed"), f"{trips_needed}")
    s2.metric(t("total_distance"), f"{total_distance:,.1f} km")
    s3.metric(t("transport_cost"), format_inr(transport_cost))
    s4.metric(t("cost_per_kg"), format_inr(cost_per_kg))

    if crop_quantity == 0:
        st.warning(t("transport_zero_qty_warn"))

    st.divider()
    st.markdown(f"### 💰 {t('financial_summary')}")
    f1, f2 = st.columns(2)
    f3, f4 = st.columns(2)
    f1.metric(t("gross_value"), format_inr(gross_value))
    f2.metric(t("packaging_cost"), format_inr(packaging_cost))
    f3.metric(t("total_expenses"), format_inr(total_expenses))
    f4.metric(t("net_amount"), format_inr(net_amount))

    if net_amount > 0:
        st.success(t("transport_positive_msg", amount=format_inr(net_amount)))
    elif net_amount < 0:
        st.warning(t("transport_negative_msg", amount=format_inr(net_amount)))
    else:
        st.info(t("transport_breakeven_msg"))

    st.caption(t("transport_note"))

    if st.button(t("back_home"), key="transport_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
