"""Buyer portal view: public browsing + authenticated purchase requests."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from auth import (
    authenticate_buyer,
    is_valid_email,
    is_valid_phone,
    register_buyer,
)
from db import (
    create_purchase_request,
    get_available_crops_df,
    get_buyer_requests_df,
)
from i18n import (
    UNITS,
    display_crop,
    display_farmer_name,
    display_location,
    display_status,
    display_unit,
    t,
)
from ui import flash, render_footer, render_page_header, render_section_title
from kisan_vani import kv_text
from views.kisan_vani_ui import render_kisan_vani_panel


def _render_account_tab() -> None:
    if st.session_state["buyer_logged_in"]:
        buyer = st.session_state["buyer_details"]
        col1, col2 = st.columns([4, 1])
        with col1:
            st.success(f"👋 {t('welcome_back')}, {buyer['name']}!")
        with col2:
            if st.button(t("logout"), key="buyer_logout_btn", use_container_width=True):
                st.session_state["buyer_logged_in"] = False
                st.session_state["buyer_details"] = None
                st.rerun()
        st.write(f"**{t('phone')}:** {buyer['phone']}")
        st.write(f"**{t('email')}:** {buyer['email']}")
        return

    st.info(t("buyer_login_prompt"))
    reg_v = st.session_state.get("buyer_reg_form_v", 0)
    login_tab, register_tab = st.tabs([t("buyer_login_tab"), t("buyer_register_tab")])

    with login_tab:
        with st.form("buyer_login_form"):
            identifier = st.text_input(t("phone_or_email"))
            password = st.text_input(t("password"), type="password")
            login_btn = st.form_submit_button(t("login"), use_container_width=True)

            if login_btn:
                if not identifier.strip() or not password:
                    st.error(t("err_login_fields"))
                else:
                    buyer = authenticate_buyer(identifier, password)
                    if buyer:
                        st.session_state["buyer_logged_in"] = True
                        st.session_state["buyer_details"] = buyer
                        flash("success", t("msg_login_success"))
                        st.rerun()
                    else:
                        st.error(t("err_invalid_credentials"))

    with register_tab:
        with st.form(f"buyer_registration_form_{reg_v}", clear_on_submit=False):
            new_name = st.text_input(t("full_name"))
            new_phone = st.text_input(t("phone"))
            new_email = st.text_input(t("email"))
            new_password = st.text_input(t("create_password"), type="password")
            confirm_password = st.text_input(t("confirm_password"), type="password")
            reg_btn = st.form_submit_button(t("create_account"), use_container_width=True)

            if reg_btn:
                if not all(
                    [
                        new_name.strip(),
                        new_phone.strip(),
                        new_email.strip(),
                        new_password,
                        confirm_password,
                    ]
                ):
                    st.error(t("err_fill_fields"))
                elif not is_valid_phone(new_phone):
                    st.error(t("err_invalid_phone"))
                elif not is_valid_email(new_email):
                    st.error(t("err_invalid_email"))
                elif len(new_password) < 8:
                    st.error(t("err_password_short"))
                elif new_password != confirm_password:
                    st.error(t("err_password_mismatch"))
                else:
                    ok, code = register_buyer(new_name, new_phone, new_email, new_password)
                    if ok:
                        st.session_state["buyer_reg_form_v"] = reg_v + 1
                        flash("success", t("msg_buyer_registered"))
                        st.rerun()
                    else:
                        msg_key = (
                            "err_duplicate_email"
                            if code == "duplicate_email"
                            else "err_duplicate_phone"
                        )
                        st.error(t(msg_key))


def _render_browse_tab() -> None:
    available_crops = get_available_crops_df()
    total_listings = len(available_crops)

    m1, m2, m3 = st.columns(3)
    m1.metric(t("available_listings"), total_listings)
    m2.metric(
        t("crop_types"),
        int(available_crops["crop_name"].nunique()) if total_listings else 0,
    )
    m3.metric(
        t("farmer_locations"),
        int(available_crops["location"].nunique()) if total_listings else 0,
    )

    render_section_title(t("browse_title"))

    if available_crops.empty:
        st.info(t("no_crops"))
        return

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        crop_search = st.text_input(
            t("search_crop"),
            placeholder=t("search_crop_placeholder"),
            key="buyer_crop_search",
        )
    with f2:
        locations = ["__ALL__"] + sorted(
            available_crops["location"].dropna().unique().tolist()
        )
        selected_loc = st.selectbox(
            t("filter_location"),
            locations,
            format_func=lambda v: t("all_locations") if v == "__ALL__" else display_location(v),
            key="buyer_loc_filter",
        )
    with f3:
        unit_choices = ["__ALL__"] + UNITS
        selected_unit = st.selectbox(
            t("filter_unit"),
            unit_choices,
            format_func=lambda v: t("all_units") if v == "__ALL__" else display_unit(v),
            key="buyer_unit_filter",
        )
    with f4:
        max_price = st.number_input(
            t("max_price"),
            min_value=0.0,
            value=0.0,
            step=10.0,
            key="buyer_max_price",
        )

    filtered = available_crops.copy()
    if crop_search.strip():
        needle = crop_search.strip().casefold()
        mask = filtered["crop_name"].apply(
            lambda c: needle in str(c).casefold() or needle in display_crop(c).casefold()
        )
        filtered = filtered[mask]
    if selected_loc != "__ALL__":
        filtered = filtered[filtered["location"] == selected_loc]
    if selected_unit != "__ALL__":
        filtered = filtered[filtered["unit"] == selected_unit]
    if max_price > 0:
        filtered = filtered[filtered["expected_price"] <= max_price]

    if filtered.empty:
        st.warning(t("no_match"))
        return

    display_df = filtered.copy()
    display_df["crop_name"] = display_df["crop_name"].apply(display_crop)
    display_df["unit"] = display_df["unit"].apply(display_unit)
    display_df["location"] = display_df["location"].apply(display_location)
    display_df["farmer_name"] = display_df["farmer_name"].apply(display_farmer_name)
    display_df["village"] = display_df["village"].apply(display_location)

    st.dataframe(
        display_df[
            [
                "listing_id",
                "crop_name",
                "remaining_qty",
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
                "remaining_qty": t("available_qty"),
                "unit": t("unit"),
                "expected_price": t("price_per_unit"),
                "location": t("location"),
                "farmer_name": t("farmer"),
                "village": t("village"),
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    render_section_title(t("send_request_title"))

    if not st.session_state["buyer_logged_in"]:
        st.info(t("login_to_request"))
        return

    buyer = st.session_state["buyer_details"]
    req_form_v = st.session_state.get("buyer_req_form_v", 0)

    crop_choices = {
        int(row.listing_id): (
            f"{display_crop(row.crop_name)} | "
            f"{row.remaining_qty:g} {display_unit(row.unit)} | "
            f"₹{row.expected_price:g}/{display_unit(row.unit)} | "
            f"{display_location(row.location)} | "
            f"{t('farmer')}: {display_farmer_name(row.farmer_name)} (#{row.listing_id})"
        )
        for row in filtered.itertuples(index=False)
    }

    with st.form(f"buyer_purchase_request_{req_form_v}", clear_on_submit=False):
        chosen_id = st.selectbox(
            t("choose_listing"),
            list(crop_choices.keys()),
            format_func=lambda cid: crop_choices[cid],
        )
        st.info(f"{t('buyer')}: {buyer['name']} | {t('phone')}: {buyer['phone']}")
        requested_qty = st.number_input(
            t("requested_quantity"),
            min_value=0.0,
            step=1.0,
        )
        submit_req = st.form_submit_button(
            t("submit_request_btn"), use_container_width=True
        )

        if submit_req:
            row = filtered[filtered["listing_id"] == chosen_id].iloc[0]
            if requested_qty <= 0:
                st.error(t("err_positive_qty"))
            else:
                ok, err_code, remaining_after = create_purchase_request(
                    crop_id=chosen_id,
                    buyer_id=int(buyer["id"]),
                    buyer_name=str(buyer["name"]),
                    buyer_phone=str(buyer["phone"]),
                    requested_quantity=requested_qty,
                )
                if ok:
                    st.session_state["buyer_req_form_v"] = req_form_v + 1
                    flash(
                        "success",
                        t(
                            "msg_request_success",
                            qty=f"{remaining_after:g}",
                            unit=display_unit(row["unit"]),
                        ),
                    )
                    st.rerun()
                elif err_code == "insufficient":
                    st.error(
                        t(
                            "err_insufficient_qty",
                            qty=f"{remaining_after:g}",
                            unit=display_unit(row["unit"]),
                        )
                    )
                else:
                    st.error(t("err_listing_unavailable"))


def _render_my_requests_tab() -> None:
    if not st.session_state["buyer_logged_in"]:
        st.info(t("buyer_login_prompt"))
        return

    buyer = st.session_state["buyer_details"]
    req_df = get_buyer_requests_df(int(buyer["id"]), str(buyer["phone"]))
    if req_df.empty:
        st.info(t("my_requests_empty"))
        return

    disp = req_df.copy()
    disp["crop_name"] = disp["crop_name"].apply(display_crop)
    disp["unit"] = disp["unit"].apply(display_unit)
    disp["location"] = disp["location"].apply(display_location)
    disp["farmer_name"] = disp["farmer_name"].apply(display_farmer_name)
    disp["status"] = disp["status"].apply(display_status)

    st.dataframe(
        disp[
            [
                "request_id",
                "crop_name",
                "requested_quantity",
                "unit",
                "expected_price",
                "location",
                "farmer_name",
                "status",
                "created_at",
            ]
        ].rename(
            columns={
                "request_id": t("request_id"),
                "crop_name": t("crop"),
                "requested_quantity": t("requested_quantity"),
                "unit": t("unit"),
                "expected_price": t("price_per_unit"),
                "location": t("location"),
                "farmer_name": t("farmer"),
                "status": t("status"),
                "created_at": t("date"),
            }
        ),
        use_container_width=True,
        hide_index=True,
    )


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("buyer_title"), t("buyer_subtitle"), "🛒")

    # Single compact welcome/logout bar when authenticated.
    if st.session_state["buyer_logged_in"]:
        buyer = st.session_state["buyer_details"]
        wcol1, wcol2 = st.columns([4, 1])
        with wcol1:
            st.success(f"👋 {t('welcome_back')}, {buyer['name']}!")
        with wcol2:
            if st.button(t("logout"), key="buyer_header_logout", use_container_width=True):
                st.session_state["buyer_logged_in"] = False
                st.session_state["buyer_details"] = None
                st.rerun()

    if st.session_state["buyer_logged_in"]:
        buyer = st.session_state["buyer_details"]
        tab_browse, tab_requests, tab_kv, tab_account = st.tabs(
            [
                t("buyer_tab_browse"),
                t("buyer_tab_my_requests"),
                kv_text("tab_label"),
                t("buyer_tab_account"),
            ]
        )
    else:
        buyer = None
        tab_browse, tab_requests, tab_account = st.tabs(
            [t("buyer_tab_browse"), t("buyer_tab_my_requests"), t("buyer_tab_account")]
        )
        tab_kv = None

    with tab_browse:
        _render_browse_tab()
    with tab_requests:
        _render_my_requests_tab()
    if tab_kv is not None and buyer is not None:
        with tab_kv:
            render_kisan_vani_panel("buyer", buyer, navigate_to)
    with tab_account:
        _render_account_tab()

    render_section_title(t("how_works_title"))
    st.info(t("how_works_text"))

    if st.button(t("back_home"), key="buyer_back_home"):
        navigate_to("home")
        st.rerun()

    render_footer(t("footer_tagline"))
