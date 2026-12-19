"""Farmer portal view: auth, crop listings, incoming requests, and notifications."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from auth import (
    authenticate_farmer,
    is_valid_email,
    is_valid_phone,
    register_farmer,
)
from db import (
    create_crop_listing,
    get_farmer_crops_df,
    get_farmer_incoming_requests_df,
    get_farmer_notifications_df,
    get_unread_notification_count,
    mark_farmer_notifications_read,
    update_crop_status,
    update_purchase_request_status,
)
from i18n import (
    CROP_STATUSES,
    REQUEST_STATUSES,
    STANDARD_CROPS,
    UNIT_PRICE_STEP,
    UNITS,
    display_crop,
    display_farmer_name,
    display_location,
    display_status,
    display_unit,
    t,
)
from ui import flash, render_footer, render_page_header
from kisan_vani import kv_text
from views.kisan_vani_ui import render_kisan_vani_panel


def _auth_error_message(code: str) -> str:
    mapping = {
        "account_not_found": "err_account_not_found",
        "account_inactive": "err_account_inactive",
        "invalid_credentials": "err_invalid_credentials",
        "status_pending": "err_status_pending",
        "status_rejected": "err_status_rejected",
        "duplicate_phone": "err_duplicate_phone",
        "duplicate_email": "err_duplicate_email",
    }
    return t(mapping.get(code, "err_invalid_credentials"))


def _render_auth_section() -> None:
    reg_counter = st.session_state.get("farmer_reg_form_v", 0)
    login_tab, register_tab = st.tabs(
        [t("farmer_login_tab"), t("farmer_register_tab")]
    )

    with login_tab:
        st.subheader(t("welcome"))
        with st.form("farmer_login_form"):
            identifier = st.text_input(t("phone_or_email"))
            password = st.text_input(t("password"), type="password")
            submitted = st.form_submit_button(t("login"), use_container_width=True)

            if submitted:
                if not identifier.strip() or not password:
                    st.error(t("err_login_fields"))
                else:
                    farmer, code = authenticate_farmer(identifier, password)
                    if farmer:
                        st.session_state["farmer_logged_in"] = True
                        st.session_state["farmer_details"] = farmer
                        flash("success", t("msg_login_success"))
                        st.rerun()
                    else:
                        st.error(_auth_error_message(code))

    with register_tab:
        st.subheader(t("farmer_register_heading"))
        with st.form(f"farmer_register_form_{reg_counter}", clear_on_submit=False):
            new_name = st.text_input(t("full_name"))
            new_phone = st.text_input(t("phone"))
            new_email = st.text_input(t("email_optional"))
            new_village = st.text_input(t("village"))
            new_password = st.text_input(t("create_password"), type="password")
            confirm_password = st.text_input(t("confirm_password"), type="password")
            reg_submitted = st.form_submit_button(t("register"), use_container_width=True)

            if reg_submitted:
                if not all(
                    [
                        new_name.strip(),
                        new_phone.strip(),
                        new_village.strip(),
                        new_password,
                        confirm_password,
                    ]
                ):
                    st.error(t("err_fill_fields"))
                elif not is_valid_phone(new_phone):
                    st.error(t("err_invalid_phone"))
                elif new_email.strip() and not is_valid_email(new_email):
                    st.error(t("err_invalid_email"))
                elif len(new_password) < 8:
                    st.error(t("err_password_short"))
                elif new_password != confirm_password:
                    st.error(t("err_password_mismatch"))
                else:
                    ok, code = register_farmer(
                        new_name,
                        new_phone,
                        new_village,
                        new_password,
                        email=new_email or None,
                    )
                    if ok:
                        st.session_state["farmer_reg_form_v"] = reg_counter + 1
                        flash("success", t("msg_farmer_registered"))
                        st.rerun()
                    else:
                        st.error(_auth_error_message(code))


@st.dialog("🔔")
def _show_farmer_alerts_dialog(farmer_id: int) -> None:
    st.subheader(t("purchase_updates"))
    notifications = get_farmer_notifications_df(farmer_id)
    if notifications.empty:
        st.info(t("no_updates"))
        return

    unread = notifications[notifications["is_read"] == 0]
    st.write(f"🔔 **{t('unread_label')}:** {len(unread)}")

    for _, notif in notifications.iterrows():
        st.markdown(f"### 🌾 {display_crop(notif['crop_name'])}")
        st.write(f"**{t('buyer')}:** {display_farmer_name(notif['buyer_name'])}")
        st.write(
            f"**{t('quantity')}:** {notif['requested_quantity']:g} "
            f"{display_unit(notif['unit'])}"
        )
        st.write(f"**{t('date')}:** {notif['created_at']}")

        status_lower = str(notif["status"]).strip().lower()
        if status_lower == "accepted":
            st.success(t("notif_accepted"))
        elif status_lower == "rejected":
            st.error(t("notif_rejected"))
        elif status_lower == "completed":
            st.info(t("notif_completed"))
        else:
            st.warning(t("notif_pending"))

        st.caption(t("notif_new") if notif["is_read"] == 0 else t("notif_read"))
        st.divider()

    if not unread.empty and st.button(
        t("mark_all_read"), key="mark_all_farmer_notifications", use_container_width=True
    ):
        mark_farmer_notifications_read(farmer_id)
        flash("success", t("msg_marked_read"))
        st.rerun()


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("farmer_title"), t("farmer_subtitle"), "👨‍🌾")

    if not st.session_state["farmer_logged_in"]:
        _render_auth_section()
        st.write("")
        if st.button(t("back_home"), key="farmer_auth_back_home"):
            navigate_to("home")
            st.rerun()
        render_footer(t("footer_tagline"))
        return

    logged_farmer = st.session_state["farmer_details"]
    farmer_id = int(logged_farmer["id"])

    st.success(f"{t('welcome')}, {display_farmer_name(logged_farmer['name'])}! 🌾")

    tab_account, tab_crops, tab_requests, tab_kv = st.tabs(
        [
            t("farmer_tab_account"),
            t("farmer_tab_crops"),
            t("farmer_tab_requests"),
            kv_text("tab_label"),
        ]
    )

    with tab_account:
        st.subheader(t("my_farmer_account"))
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**{t('full_name')}:** {display_farmer_name(logged_farmer['name'])}")
            st.write(f"**{t('phone')}:** {logged_farmer['phone']}")
            if logged_farmer.get("email"):
                st.write(f"**{t('email')}:** {logged_farmer['email']}")
        with col2:
            st.write(f"**{t('village')}:** {display_location(logged_farmer['village'])}")
            st.write(
                f"**{t('account_status')}:** {display_status(logged_farmer['account_status'])}"
            )

        st.divider()
        if st.button(f"🚪 {t('logout')}", use_container_width=True, key="farmer_logout"):
            st.session_state["farmer_logged_in"] = False
            st.session_state["farmer_details"] = None
            st.rerun()

    with tab_crops:
        st.subheader(t("add_produce"))
        crop_form_v = st.session_state.get("farmer_crop_form_v", 0)

        # Keep crop & unit selectors outside st.form so conditional "Other" input
        # and unit-aware price steps update immediately.
        sel_col1, sel_col2 = st.columns(2)
        with sel_col1:
            crop_options = STANDARD_CROPS + ["Other"]
            crop_selection = st.selectbox(
                t("crop_name"),
                crop_options,
                format_func=lambda c: t("other") if c == "Other" else display_crop(c),
                key=f"farmer_crop_select_{crop_form_v}",
            )
        with sel_col2:
            selected_unit = st.selectbox(
                t("quantity_unit"),
                UNITS,
                format_func=display_unit,
                key=f"farmer_unit_select_{crop_form_v}",
            )

        price_step = UNIT_PRICE_STEP.get(selected_unit, 1.0)

        with st.form(f"farmer_crop_form_{crop_form_v}", clear_on_submit=False):
            if crop_selection == "Other":
                crop_name = st.text_input(t("other_crop"))
            else:
                crop_name = crop_selection

            col1, col2 = st.columns(2)
            with col1:
                quantity = st.number_input(
                    f"{t('quantity')} ({display_unit(selected_unit)})",
                    min_value=0.0,
                    step=1.0,
                )
            with col2:
                expected_price = st.number_input(
                    t("expected_price_unit", unit=display_unit(selected_unit)),
                    min_value=0.0,
                    step=price_step,
                )

            location = st.text_input(
                t("selling_location"),
                value=logged_farmer["village"],
            )
            add_crop = st.form_submit_button(t("add_listing_btn"), use_container_width=True)

            if add_crop:
                if not crop_name.strip() or not location.strip():
                    st.error(t("err_complete_crop"))
                elif quantity <= 0 or expected_price <= 0:
                    st.error(t("err_positive_values"))
                else:
                    create_crop_listing(
                        farmer_id=farmer_id,
                        crop_name=crop_name,
                        quantity=quantity,
                        unit=selected_unit,
                        location=location,
                        expected_price=expected_price,
                    )
                    st.session_state["farmer_crop_form_v"] = crop_form_v + 1
                    flash("success", t("msg_crop_added"))
                    st.rerun()

        st.divider()
        st.subheader(t("my_listings"))
        crop_df = get_farmer_crops_df(farmer_id)

        if crop_df.empty:
            st.info(t("no_farmer_listings"))
        else:
            st.metric(t("total_listings"), len(crop_df))
            view_df = crop_df.copy()
            view_df["crop_name"] = view_df["crop_name"].apply(display_crop)
            view_df["unit"] = view_df["unit"].apply(display_unit)
            view_df["location"] = view_df["location"].apply(display_location)
            view_df["status"] = view_df["status"].apply(display_status)

            st.dataframe(
                view_df[
                    [
                        "listing_id",
                        "crop_name",
                        "quantity",
                        "remaining_qty",
                        "unit",
                        "location",
                        "expected_price",
                        "status",
                    ]
                ].rename(
                    columns={
                        "listing_id": t("listing_id"),
                        "crop_name": t("crop"),
                        "quantity": t("quantity"),
                        "remaining_qty": t("remaining_qty"),
                        "unit": t("unit"),
                        "location": t("location"),
                        "expected_price": t("price_per_unit"),
                        "status": t("status"),
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown(f"#### {t('update_my_listing')}")
            ucol1, ucol2 = st.columns(2)
            with ucol1:
                selected_listing_id = st.selectbox(
                    t("listing_id"),
                    crop_df["listing_id"].tolist(),
                    key="farmer_update_listing_id",
                )
            with ucol2:
                new_crop_status = st.selectbox(
                    t("new_status"),
                    CROP_STATUSES,
                    format_func=display_status,
                    key="farmer_update_listing_status",
                )
            if st.button(t("update_status_btn"), key="farmer_update_status_btn"):
                update_crop_status(selected_listing_id, new_crop_status, farmer_id=farmer_id)
                flash("success", t("msg_status_updated"))
                st.rerun()

    with tab_requests:
        st.subheader(t("farmer_tab_requests"))
        st.caption(t("incoming_requests_help"))
        req_df = get_farmer_incoming_requests_df(farmer_id)

        if req_df.empty:
            st.info(t("no_incoming_requests"))
        else:
            disp_req = req_df.copy()
            disp_req["crop_name"] = disp_req["crop_name"].apply(display_crop)
            disp_req["unit"] = disp_req["unit"].apply(display_unit)
            disp_req["buyer_name"] = disp_req["buyer_name"].apply(display_farmer_name)
            disp_req["status"] = disp_req["status"].apply(display_status)

            st.dataframe(
                disp_req[
                    [
                        "request_id",
                        "listing_id",
                        "crop_name",
                        "requested_quantity",
                        "unit",
                        "buyer_name",
                        "buyer_phone",
                        "status",
                        "created_at",
                    ]
                ].rename(
                    columns={
                        "request_id": t("request_id"),
                        "listing_id": t("listing_id"),
                        "crop_name": t("crop"),
                        "requested_quantity": t("requested_quantity"),
                        "unit": t("unit"),
                        "buyer_name": t("buyer"),
                        "buyer_phone": t("phone"),
                        "status": t("status"),
                        "created_at": t("date"),
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            rcol1, rcol2 = st.columns(2)
            with rcol1:
                sel_req_id = st.selectbox(
                    t("select_request"),
                    req_df["request_id"].tolist(),
                    key="farmer_manage_req_id",
                )
            with rcol2:
                sel_req_status = st.selectbox(
                    t("new_status"),
                    REQUEST_STATUSES,
                    format_func=display_status,
                    key="farmer_manage_req_status",
                )
            if st.button(t("update_request_btn"), key="farmer_update_req_btn"):
                result = update_purchase_request_status(
                    sel_req_id, sel_req_status, farmer_id=farmer_id
                )
                if result == "updated":
                    flash("success", t("msg_request_updated"))
                elif result == "unchanged":
                    flash("info", t("msg_request_unchanged"))
                else:
                    flash("error", t("err_request_not_found"))
                st.rerun()

    with tab_kv:
        render_kisan_vani_panel("farmer", logged_farmer, navigate_to)

    st.divider()
    st.subheader(t("notifications_title"))
    st.caption(t("notifications_desc"))

    unread_count = get_unread_notification_count(farmer_id)
    st.markdown(f"### 🔔 {t('unread_label')}: {unread_count}")
    if st.button(
        t("check_updates_btn"), key="open_farmer_alert_popup", use_container_width=True
    ):
        _show_farmer_alerts_dialog(farmer_id)

    st.write("")
    if st.button(t("back_home"), key="farmer_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
