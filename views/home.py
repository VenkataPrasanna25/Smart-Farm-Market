"""Home dashboard view for Smart Farm Market."""

from __future__ import annotations

import html
from typing import Callable

import streamlit as st

from i18n import t
from ui import render_footer, render_page_header, render_section_title


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("home_title"), t("home_subtitle"), "🌾")

    st.html(
        f"""
        <div class="hero">
            <h1>{html.escape(t("hero_heading"))}</h1>
            <p>{html.escape(t("hero_body"))}</p>
            <p><b>{html.escape(t("hero_bold"))}</b></p>
        </div>
        """
    )

    render_section_title(t("our_platform"))

    metrics = [
        ("🌾", t("plat_1_title"), t("plat_1_desc")),
        ("🤝", t("plat_2_title"), t("plat_2_desc")),
        ("📈", t("plat_3_title"), t("plat_3_desc")),
        ("🌍", t("plat_4_title"), t("plat_4_desc")),
    ]
    cols = st.columns(4)
    for col, (icon, label, desc) in zip(cols, metrics):
        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div style="font-size:24px;">{icon}</div>
                    <div class="metric-value">{html.escape(label)}</div>
                    <div class="metric-label">{html.escape(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    render_section_title(t("explore_services"))

    services = [
        ("farmer", t("svc_farmer_title"), t("svc_farmer_desc"), t("svc_farmer_btn")),
        ("buyer", t("svc_buyer_title"), t("svc_buyer_desc"), t("svc_buyer_btn")),
        ("market", t("svc_market_title"), t("svc_market_desc"), t("svc_market_btn")),
        ("transport", t("svc_transport_title"), t("svc_transport_desc"), t("svc_transport_btn")),
    ]

    for row_start in (0, 2):
        row_cols = st.columns(2)
        for col, (target, title, desc, btn_label) in zip(
            row_cols, services[row_start : row_start + 2]
        ):
            with col:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div class="info-card-body">
                            <h3>{html.escape(title)}</h3>
                            <p>{html.escape(desc)}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.button(
                        btn_label,
                        key=f"home_svc_{target}",
                        on_click=navigate_to,
                        args=(target,),
                        use_container_width=True,
                    )

    render_section_title(t("why_title"))
    st.info(t("why_info"))

    render_footer(t("footer_tagline"))
