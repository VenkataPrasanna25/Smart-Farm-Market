"""Smart Farm Market — main Streamlit entry point."""

from __future__ import annotations

import streamlit as st

from db import ensure_initialized
from i18n import LANGUAGES, current_language, t
from ui import inject_global_css, render_flash
from views import admin, alerts, buyer, farmer, home, market, packaging, transport

st.set_page_config(
    page_title="Smart Farm Market",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGE_ROUTES = [
    ("home", "nav_home", home.render),
    ("farmer", "nav_farmer", farmer.render),
    ("buyer", "nav_buyer", buyer.render),
    ("market", "nav_market", market.render),
    ("transport", "nav_transport", transport.render),
    ("alerts", "nav_alerts", alerts.render),
    ("packaging", "nav_packaging", packaging.render),
    ("admin", "nav_admin", admin.render),
]

VALID_PAGE_IDS = [page_id for page_id, _, _ in PAGE_ROUTES]


def init_session_state() -> None:
    """Initialize all session keys once at top level."""
    defaults: dict[str, object] = {
        "navigation": "home",
        "selected_language": "English",
        "farmer_logged_in": False,
        "farmer_details": None,
        "buyer_logged_in": False,
        "buyer_details": None,
        "admin_logged_in": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if st.session_state["selected_language"] not in LANGUAGES:
        st.session_state["selected_language"] = "English"
    if st.session_state["navigation"] not in VALID_PAGE_IDS:
        st.session_state["navigation"] = "home"


def navigate_to(page_id: str) -> None:
    if page_id in VALID_PAGE_IDS:
        st.session_state["navigation"] = page_id


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(f"# 🌾 {t('brand_title')}")
        st.markdown(f"### {t('brand_subtitle')}")
        st.markdown("---")

        st.markdown(f"### {t('select_language')}")
        selected_lang = st.selectbox(
            "Language",
            LANGUAGES,
            index=LANGUAGES.index(current_language()),
            key="language_selector",
            label_visibility="collapsed",
        )
        if selected_lang != st.session_state["selected_language"]:
            st.session_state["selected_language"] = selected_lang
            st.rerun()

        st.markdown("---")
        st.markdown(f"**{t('navigation')}**")

        current_id = st.session_state["navigation"]
        selected_id = st.radio(
            "Navigate",
            VALID_PAGE_IDS,
            index=VALID_PAGE_IDS.index(current_id),
            format_func=lambda pid: t(f"nav_{pid}"),
            key=f"sidebar_nav_{current_language()}",
            label_visibility="collapsed",
        )
        st.session_state["navigation"] = selected_id

        st.markdown("---")
        st.markdown(f"### {t('mission_title')}")
        st.caption(t("mission_text"))
        st.markdown("---")
        st.caption(t("tagline"))
        st.caption(t("version_label"))

    return selected_id


def main() -> None:
    init_session_state()
    ensure_initialized()
    inject_global_css()

    active_page = render_sidebar()
    render_flash()

    route_map = {page_id: renderer for page_id, _, renderer in PAGE_ROUTES}
    route_map[active_page](navigate_to)


if __name__ == "__main__":
    main()
