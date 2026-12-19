"""Authenticated Admin Dashboard (never exposes password hashes)."""

from __future__ import annotations

from typing import Callable

import plotly.express as px
import streamlit as st

from auth import authenticate_admin, is_admin_configured
from db import (
    get_admin_alerts_df,
    get_admin_crops_df,
    get_admin_farmers_df,
    get_admin_requests_df,
    get_pending_farmers_df,
    set_farmer_account_status,
    update_crop_status,
    update_purchase_request_status,
)
from i18n import (
    CROP_STATUSES,
    REQUEST_STATUSES,
    display_condition,
    display_crop,
    display_farmer_name,
    display_location,
    display_status,
    display_unit,
    t,
)
from ui import flash, mask_phone, render_footer, render_page_header


def _render_admin_login(navigate_to: Callable[[str], None]) -> None:
    if not is_admin_configured():
        st.warning(t("admin_not_configured"))
        if st.button(t("back_home"), key="admin_unconf_back"):
            navigate_to("home")
            st.rerun()
        render_footer(t("footer_tagline"))
        return

    st.subheader(t("admin_login_heading"))
    with st.form("admin_login_form"):
        username = st.text_input(t("admin_username"))
        password = st.text_input(t("password"), type="password")
        submitted = st.form_submit_button(t("login"), use_container_width=True)

        if submitted:
            if authenticate_admin(username, password):
                st.session_state["admin_logged_in"] = True
                flash("success", t("msg_login_success"))
                st.rerun()
            else:
                st.error(t("admin_bad_creds"))

    if st.button(t("back_home"), key="admin_auth_back"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("admin_title"), t("admin_subtitle"), "⚙️")

    if not st.session_state.get("admin_logged_in"):
        _render_admin_login(navigate_to)
        return

    lcol1, lcol2 = st.columns([4, 1])
    with lcol2:
        if st.button(t("logout"), key="admin_logout_btn", use_container_width=True):
            st.session_state["admin_logged_in"] = False
            st.rerun()

    farmers = get_admin_farmers_df()
    crops = get_admin_crops_df()
    requests = get_admin_requests_df()
    alerts = get_admin_alerts_df()

    st.markdown(f"### 📊 {t('admin_overview')}")
    total_farmers = len(farmers)
    total_crops = len(crops)
    available_crops = int((crops["status"] == "Available").sum()) if not crops.empty else 0
    total_requests = len(requests)
    pending_reqs = int((requests["status"] == "Pending").sum()) if not requests.empty else 0
    accepted_reqs = int((requests["status"] == "Accepted").sum()) if not requests.empty else 0
    rejected_reqs = int((requests["status"] == "Rejected").sum()) if not requests.empty else 0
    completed_reqs = int((requests["status"] == "Completed").sum()) if not requests.empty else 0

    r1c1, r1c2, r1c3 = st.columns(3)
    r1c1.metric(f"👨‍🌾 {t('admin_reg_farmers')}", total_farmers)
    r1c2.metric(f"🌾 {t('admin_total_crops')}", total_crops)
    r1c3.metric(f"🟢 {t('admin_avail_crops')}", available_crops)

    r2c1, r2c2, r2c3 = st.columns(3)
    r2c1.metric(f"🛒 {t('admin_total_reqs')}", total_requests)
    r2c2.metric(f"🔔 {t('admin_price_alerts')}", len(alerts))
    r2c3.metric(f"⏳ {t('admin_pending_reqs')}", pending_reqs)

    st.markdown(f"### 📋 {t('admin_req_status_overview')}")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric(f"⏳ {display_status('Pending')}", pending_reqs)
    sc2.metric(f"✅ {display_status('Accepted')}", accepted_reqs)
    sc3.metric(f"❌ {display_status('Rejected')}", rejected_reqs)
    sc4.metric(f"🎉 {display_status('Completed')}", completed_reqs)

    st.divider()

    tab_farmers, tab_crops, tab_reqs, tab_alerts = st.tabs(
        [
            t("admin_tab_farmers"),
            t("admin_tab_crops"),
            t("admin_tab_requests"),
            t("admin_tab_alerts"),
        ]
    )

    with tab_farmers:
        st.subheader(t("admin_reg_farmers_title"))
        if farmers.empty:
            st.info(t("admin_no_farmers"))
        else:
            hide_phones = st.checkbox(
                t("admin_mask_phones"), value=True, key="admin_mask_phones_cb"
            )
            f_view = farmers.copy()
            if hide_phones:
                f_view["phone"] = f_view["phone"].apply(mask_phone)
            f_view["name"] = f_view["name"].apply(display_farmer_name)
            f_view["village"] = f_view["village"].apply(display_location)
            f_view["account_status"] = f_view["account_status"].apply(display_status)

            st.dataframe(
                f_view.rename(
                    columns={
                        "id": "ID",
                        "name": t("full_name"),
                        "phone": t("phone"),
                        "email": t("email"),
                        "village": t("village"),
                        "account_status": t("account_status"),
                        "created_at": t("date"),
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            # CSV export also omits password_hash and respects phone masking.
            st.download_button(
                t("admin_download_farmers"),
                f_view.to_csv(index=False).encode("utf-8"),
                file_name="farmer_records.csv",
                mime="text/csv",
                key="download_farmers_csv",
            )

        st.divider()
        st.subheader(t("admin_approvals_title"))
        pending_farmers = get_pending_farmers_df()
        if pending_farmers.empty:
            st.success(t("admin_no_pending"))
        else:
            st.write(t("admin_pending_help"))
            p_view = pending_farmers.copy()
            p_view["name"] = p_view["name"].apply(display_farmer_name)
            p_view["village"] = p_view["village"].apply(display_location)
            p_view["account_status"] = p_view["account_status"].apply(display_status)
            st.dataframe(p_view, use_container_width=True, hide_index=True)

            farmer_ids = pending_farmers["id"].tolist()
            selected_fid = st.selectbox(
                t("admin_select_farmer"),
                farmer_ids,
                format_func=lambda fid: (
                    f"{display_farmer_name(pending_farmers.loc[pending_farmers['id'] == fid, 'name'].iloc[0])} "
                    f"(ID: {fid})"
                ),
                key="admin_pending_farmer_sel",
            )
            ac1, ac2 = st.columns(2)
            with ac1:
                if st.button(t("admin_approve_btn"), key="admin_approve_btn", use_container_width=True):
                    set_farmer_account_status(selected_fid, "Approved")
                    flash("success", t("msg_farmer_approved"))
                    st.rerun()
            with ac2:
                if st.button(t("admin_reject_btn"), key="admin_reject_btn", use_container_width=True):
                    set_farmer_account_status(selected_fid, "Rejected")
                    flash("warning", t("msg_farmer_rejected"))
                    st.rerun()

    with tab_crops:
        st.subheader(t("admin_all_crops"))
        if crops.empty:
            st.info(t("no_crops"))
        else:
            c_view = crops.copy()
            c_view["farmer_name"] = c_view["farmer_name"].apply(display_farmer_name)
            c_view["crop_name"] = c_view["crop_name"].apply(display_crop)
            c_view["unit"] = c_view["unit"].apply(display_unit)
            c_view["location"] = c_view["location"].apply(display_location)
            c_view["status"] = c_view["status"].apply(display_status)

            st.dataframe(
                c_view.rename(
                    columns={
                        "listing_id": t("listing_id"),
                        "farmer_name": t("farmer"),
                        "crop_name": t("crop"),
                        "quantity": t("quantity"),
                        "unit": t("unit"),
                        "location": t("location"),
                        "expected_price": t("price_per_unit"),
                        "status": t("status"),
                        "created_at": t("date"),
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                t("admin_download_crops"),
                c_view.to_csv(index=False).encode("utf-8"),
                file_name="crop_records.csv",
                mime="text/csv",
                key="download_crops_csv",
            )

            st.markdown(f"### {t('update_my_listing')}")
            u1, u2 = st.columns(2)
            with u1:
                sel_lid = st.selectbox(
                    t("listing_id"),
                    crops["listing_id"].tolist(),
                    key="admin_listing_id",
                )
            with u2:
                new_c_status = st.selectbox(
                    t("new_status"),
                    CROP_STATUSES,
                    format_func=display_status,
                    key="admin_listing_status",
                )
            if st.button(t("update_status_btn"), key="admin_update_crop_btn"):
                update_crop_status(sel_lid, new_c_status)
                flash("success", t("msg_status_updated"))
                st.rerun()

    with tab_reqs:
        st.subheader(t("admin_buyer_requests"))
        if requests.empty:
            st.info(t("no_incoming_requests"))
        else:
            r_view = requests.copy()
            r_view["buyer_name"] = r_view["buyer_name"].apply(display_farmer_name)
            r_view["buyer_phone"] = r_view["buyer_phone"].apply(mask_phone)
            r_view["crop_name"] = r_view["crop_name"].apply(display_crop)
            r_view["unit"] = r_view["unit"].apply(display_unit)
            r_view["farmer_name"] = r_view["farmer_name"].apply(display_farmer_name)
            r_view["status"] = r_view["status"].apply(display_status)

            st.dataframe(
                r_view.rename(
                    columns={
                        "request_id": t("request_id"),
                        "buyer_name": t("buyer"),
                        "buyer_phone": t("phone"),
                        "crop_name": t("crop"),
                        "requested_quantity": t("requested_quantity"),
                        "unit": t("unit"),
                        "farmer_name": t("farmer"),
                        "status": t("status"),
                        "created_at": t("date"),
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            rc1, rc2 = st.columns(2)
            with rc1:
                sel_rid = st.selectbox(
                    t("select_request"),
                    requests["request_id"].tolist(),
                    key="admin_request_id",
                )
            with rc2:
                new_r_status = st.selectbox(
                    t("new_status"),
                    REQUEST_STATUSES,
                    format_func=display_status,
                    key="admin_request_status",
                )
            if st.button(t("update_request_btn"), key="admin_update_req_btn"):
                res = update_purchase_request_status(sel_rid, new_r_status)
                if res == "updated":
                    flash("success", t("msg_request_updated"))
                elif res == "unchanged":
                    flash("info", t("msg_request_unchanged"))
                else:
                    flash("error", t("err_request_not_found"))
                st.rerun()

            st.download_button(
                t("admin_download_requests"),
                r_view.to_csv(index=False).encode("utf-8"),
                file_name="purchase_requests.csv",
                mime="text/csv",
                key="download_requests_csv",
            )

    with tab_alerts:
        st.subheader(t("admin_saved_alerts"))
        if alerts.empty:
            st.info(t("admin_no_alerts"))
        else:
            a_view = alerts.copy()
            a_view["crop_name"] = a_view["crop_name"].apply(display_crop)
            a_view["unit"] = a_view["unit"].apply(display_unit)
            a_view["condition"] = a_view["condition"].apply(display_condition)
            st.dataframe(a_view, use_container_width=True, hide_index=True)
            st.metric(t("admin_price_alerts"), len(alerts))

    st.divider()
    st.markdown(f"### 📊 {t('admin_req_chart_title')}")
    if not requests.empty:
        summary = (
            requests["status"]
            .value_counts()
            .reindex(REQUEST_STATUSES, fill_value=0)
            .reset_index()
        )
        summary.columns = ["status", "count"]
        summary["status_label"] = summary["status"].apply(display_status)
        fig = px.pie(
            summary,
            names="status_label",
            values="count",
            hole=0.4,
            title=t("admin_req_chart_title"),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(t("admin_no_req_chart"))

    st.markdown(f"### 📈 {t('admin_marketplace_summary')}")
    if not crops.empty:
        # Group by BOTH crop_name and unit so Kg / Quintal / Tonne are never averaged together.
        crop_summary = (
            crops.groupby(["crop_name", "unit"], as_index=False)
            .agg(
                total_listings=("listing_id", "count"),
                avg_price=("expected_price", "mean"),
            )
        )
        crop_summary["crop_label"] = crop_summary["crop_name"].apply(display_crop)
        crop_summary["unit_label"] = crop_summary["unit"].apply(display_unit)
        crop_summary["chart_key"] = (
            crop_summary["crop_label"] + " (" + crop_summary["unit_label"] + ")"
        )

        st.bar_chart(crop_summary.set_index("chart_key")["total_listings"])
        st.dataframe(
            crop_summary[["crop_label", "unit_label", "total_listings", "avg_price"]]
            .rename(
                columns={
                    "crop_label": t("crop"),
                    "unit_label": t("unit"),
                    "total_listings": t("listings_col"),
                    "avg_price": t("avg_price_col"),
                }
            )
            .round(2),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(t("admin_no_summary"))

    if st.button(t("back_home"), key="admin_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
