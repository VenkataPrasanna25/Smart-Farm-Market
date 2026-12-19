"""User-scoped price alerts view (single query matching, no N+1 DB calls)."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from db import (
    create_price_alert,
    delete_price_alert,
    get_available_crops_df,
    get_distinct_crop_names,
    get_price_alerts_df,
)
from i18n import (
    ALERT_CONDITIONS,
    STANDARD_CROPS,
    UNIT_PRICE_STEP,
    UNITS,
    display_condition,
    display_crop,
    display_farmer_name,
    display_location,
    display_unit,
    t,
)
from ui import flash, format_inr, render_footer, render_page_header, render_section_title


def _current_owner() -> tuple[str | None, int | None]:
    if st.session_state.get("buyer_logged_in") and st.session_state.get("buyer_details"):
        return "buyer", int(st.session_state["buyer_details"]["id"])
    if st.session_state.get("farmer_logged_in") and st.session_state.get("farmer_details"):
        return "farmer", int(st.session_state["farmer_details"]["id"])
    return None, None


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("alerts_title"), t("alerts_subtitle"), "🔔")

    owner_role, owner_id = _current_owner()
    if owner_role is None or owner_id is None:
        st.info(t("alerts_login_required"))
        col1, col2 = st.columns(2)
        with col1:
            if st.button(t("svc_farmer_btn"), key="alerts_go_farmer"):
                navigate_to("farmer")
                st.rerun()
        with col2:
            if st.button(t("svc_buyer_btn"), key="alerts_go_buyer"):
                navigate_to("buyer")
                st.rerun()
        render_footer(t("footer_tagline"))
        return

    render_section_title(t("create_alert_title"))

    existing_crops = get_distinct_crop_names()
    all_crop_names = sorted({*STANDARD_CROPS, *existing_crops})

    custom_crop = st.toggle(t("custom_crop_toggle"), value=False, key="alert_custom_toggle")
    sel_col1, sel_col2 = st.columns(2)
    with sel_col1:
        if custom_crop:
            chosen_crop = st.text_input(t("other_crop"), key="alert_custom_crop")
        else:
            chosen_crop = st.selectbox(
                t("select_crop"),
                all_crop_names,
                format_func=display_crop,
                key="alert_crop_select",
            )
    with sel_col2:
        chosen_unit = st.selectbox(
            t("quantity_unit"),
            UNITS,
            format_func=display_unit,
            key="alert_unit_select",
        )

    form_v = st.session_state.get("alert_form_v", 0)
    with st.form(f"create_price_alert_{form_v}", clear_on_submit=False):
        target_price = st.number_input(
            t("target_price_label", unit=display_unit(chosen_unit)),
            min_value=0.01,
            value=50.0,
            step=UNIT_PRICE_STEP.get(chosen_unit, 1.0),
        )
        condition = st.selectbox(
            t("alert_condition"),
            ALERT_CONDITIONS,
            format_func=display_condition,
        )
        save_btn = st.form_submit_button(t("save_alert_btn"), use_container_width=True)

        if save_btn:
            if not chosen_crop.strip():
                st.error(t("err_complete_crop"))
            else:
                create_price_alert(
                    crop_name=chosen_crop,
                    unit=chosen_unit,
                    target_price=target_price,
                    condition=condition,
                    owner_role=owner_role,
                    owner_id=owner_id,
                )
                st.session_state["alert_form_v"] = form_v + 1
                flash("success", t("msg_alert_saved"))
                st.rerun()

    st.divider()
    render_section_title(t("saved_alerts_title"))

    alerts_df = get_price_alerts_df(owner_role, owner_id)
    if alerts_df.empty:
        st.info(t("no_alerts"))
    else:
        st.metric(t("total_saved_alerts"), len(alerts_df))
        # Fetch active listings ONCE instead of executing N+1 queries in a loop.
        available_df = get_available_crops_df()
        if not available_df.empty:
            available_df["_crop_lower"] = available_df["crop_name"].str.strip().str.casefold()

        for _, alert in alerts_df.iterrows():
            crop_label = display_crop(alert["crop_name"])
            unit_label = display_unit(alert["unit"])
            with st.container(border=True):
                st.subheader(f"🌾 {crop_label} ({unit_label})")
                c1, c2 = st.columns(2)
                with c1:
                    st.metric(
                        t("target_price"),
                        f"{format_inr(float(alert['target_price']))} / {unit_label}",
                    )
                with c2:
                    st.write(f"**{t('condition')}**")
                    st.write(display_condition(alert["condition"]))

                if available_df.empty:
                    matching = available_df
                else:
                    matching = available_df[
                        (available_df["_crop_lower"] == str(alert["crop_name"]).strip().casefold())
                        & (available_df["unit"] == alert["unit"])
                    ].sort_values("expected_price", ascending=True)

                if matching.empty:
                    st.info(t("no_active_for_crop"))
                else:
                    if alert["condition"] == "At or below target price":
                        reached = matching[matching["expected_price"] <= alert["target_price"]]
                        closest = float(matching["expected_price"].min())
                    else:
                        reached = matching[matching["expected_price"] >= alert["target_price"]]
                        closest = float(matching["expected_price"].max())

                    if not reached.empty:
                        st.success(t("target_reached", count=len(reached)))
                        disp = reached.copy()
                        disp["farmer_name"] = disp["farmer_name"].apply(display_farmer_name)
                        disp["crop_name"] = disp["crop_name"].apply(display_crop)
                        disp["unit"] = disp["unit"].apply(display_unit)
                        disp["location"] = disp["location"].apply(display_location)
                        st.dataframe(
                            disp[
                                [
                                    "listing_id",
                                    "farmer_name",
                                    "crop_name",
                                    "remaining_qty",
                                    "unit",
                                    "location",
                                    "expected_price",
                                ]
                            ].rename(
                                columns={
                                    "listing_id": t("listing_id"),
                                    "farmer_name": t("farmer"),
                                    "crop_name": t("crop"),
                                    "remaining_qty": t("available_qty"),
                                    "unit": t("unit"),
                                    "location": t("location"),
                                    "expected_price": t("price_per_unit"),
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.warning(t("target_not_reached"))
                        st.write(
                            t(
                                "closest_price",
                                price=format_inr(closest),
                                unit=unit_label,
                            )
                        )

        st.divider()
        st.markdown(f"### {t('manage_alerts')}")
        alert_choices = {
            int(row["id"]): (
                f"{display_crop(row['crop_name'])} | "
                f"{format_inr(float(row['target_price']))}/{display_unit(row['unit'])} | "
                f"{display_condition(row['condition'])} | #{row['id']}"
            )
            for _, row in alerts_df.iterrows()
        }
        selected_alert_id = st.selectbox(
            t("select_alert_delete"),
            list(alert_choices.keys()),
            format_func=lambda aid: alert_choices[aid],
            key="delete_alert_select",
        )
        if st.button(t("delete_alert_btn"), key="delete_price_alert_btn"):
            delete_price_alert(selected_alert_id, owner_role, owner_id)
            flash("success", t("msg_alert_deleted"))
            st.rerun()

    st.caption(t("alerts_caption"))

    if st.button(t("back_home"), key="alerts_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
