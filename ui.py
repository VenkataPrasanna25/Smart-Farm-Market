"""Shared styling, layout helpers, and flash notifications."""

from __future__ import annotations

import html

import streamlit as st


def inject_global_css() -> None:
    """Inject consistent light-theme CSS with Telugu and Devanagari font fallbacks."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600;700&family=Noto+Sans+Telugu:wght@400;500;600;700&family=Poppins:wght@400;500;600;700;800&display=swap');

        html, body, .stApp, [class*="css"] {
            font-family: 'Poppins', 'Noto Sans Telugu', 'Noto Sans Devanagari', sans-serif;
            color: #173F2A;
        }

        .stApp {
            background-color: #F7F8F1 !important;
        }

        /* Guarantee high-contrast text on main pane even if browser prefers dark mode */
        .main h1, .main h2, .main h3, .main h4,
        .main p, .main li, .main label,
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"] p,
        [data-testid="stTabs"] button p {
            color: #173F2A !important;
        }

        [data-testid="stCaptionContainer"] p {
            color: #556653 !important;
        }

        /* Keep metric numbers clean without ugly mid-currency ellipses */
        [data-testid="stMetricValue"] {
            font-size: clamp(1.15rem, 1.8vw, 1.65rem) !important;
            white-space: normal !important;
            overflow-wrap: anywhere !important;
        }

        [data-testid="stMetricLabel"] p {
            white-space: normal !important;
            line-height: 1.3 !important;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: #173F2A !important;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: #F1F6F0 !important;
        }

        [data-testid="stSidebar"] hr {
            border-color: #52765D !important;
        }

        /* Sidebar language selectbox */
        section[data-testid="stSidebar"] div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            border: 1px solid #A5D6A7 !important;
        }

        section[data-testid="stSidebar"] div[data-testid="stSelectbox"] div[data-baseweb="select"] * {
            color: #173F2A !important;
            -webkit-text-fill-color: #173F2A !important;
            font-weight: 600 !important;
        }

        ul[role="listbox"] li {
            background-color: #FFFFFF !important;
            color: #173F2A !important;
        }

        ul[role="listbox"] li * {
            color: #173F2A !important;
            -webkit-text-fill-color: #173F2A !important;
        }

        /* Sidebar radio nav */
        [data-testid="stSidebar"] [data-testid="stRadio"] label {
            background: #245638;
            border: 1px solid #3D7650;
            border-radius: 10px;
            padding: 10px 13px;
            margin-bottom: 8px;
            transition: background 0.2s ease, transform 0.2s ease;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] label p {
            color: #FFFFFF !important;
            font-size: 14.5px;
            font-weight: 600;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
            background: #347B4A;
            border-color: #8BC99A;
            transform: translateX(3px);
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
            background: #A5D6A7;
            border: 2px solid #D5F0D6;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
            color: #173F2A !important;
            font-weight: 800;
        }

        /* Page headings */
        .main-title {
            color: #173F2A;
            font-size: clamp(1.75rem, 3vw, 2.35rem);
            font-weight: 800;
            line-height: 1.25;
            margin-bottom: 4px;
        }

        .nowrap-emoji {
            white-space: nowrap;
        }

        .subtitle {
            color: #556653;
            font-size: 15px;
            margin-bottom: 12px;
        }

        .section-title {
            color: #204B31;
            font-size: 22px;
            font-weight: 800;
            margin-top: 26px;
            margin-bottom: 14px;
        }

        /* Hero banner */
        .hero {
            background: linear-gradient(120deg, #174D31, #347B4A);
            padding: 36px;
            border-radius: 18px;
            color: #FFFFFF;
            margin-bottom: 22px;
        }

        .hero h1 {
            color: #FFFFFF !important;
            font-size: clamp(1.5rem, 2.6vw, 2.1rem);
            font-weight: 800;
            margin-top: 0;
        }

        .hero p {
            color: #E6F2E6 !important;
            font-size: 15.5px;
            line-height: 1.6;
        }

        /* Cards */
        .metric-card {
            background: #FFFFFF;
            padding: 18px 20px;
            border-radius: 14px;
            border-left: 5px solid #4B8B57;
            box-shadow: 0 3px 10px rgba(32, 75, 49, 0.06);
            min-height: 124px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }

        .metric-label {
            color: #556653;
            font-size: 13px;
            margin-top: 2px;
        }

        .metric-value {
            color: #204B31;
            font-size: 18px;
            font-weight: 700;
            line-height: 1.3;
            word-break: normal;
            overflow-wrap: normal;
        }

        .info-card-body {
            min-height: 138px;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
        }

        .info-card-body h3 {
            color: #245638 !important;
            font-size: 19px;
            font-weight: 700;
            margin: 0 0 8px 0;
        }

        .info-card-body p {
            color: #4D5E4D !important;
            font-size: 14px;
            line-height: 1.65;
            margin: 0;
        }

        /* Buttons & Form Submit Buttons */
        .stButton > button,
        .stFormSubmitButton > button,
        .stDownloadButton > button {
            background: linear-gradient(135deg, #267344, #174D31) !important;
            color: #FFFFFF !important;
            border: 1px solid #267344 !important;
            border-radius: 11px !important;
            padding: 10px 18px !important;
            min-height: 46px !important;
            font-size: 14.5px !important;
            font-weight: 700 !important;
            width: 100% !important;
            box-shadow: 0 3px 8px rgba(23, 77, 49, 0.14);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }

        .stButton > button p,
        .stFormSubmitButton > button p,
        .stDownloadButton > button p {
            color: #FFFFFF !important;
        }

        .stButton > button:hover,
        .stFormSubmitButton > button:hover,
        .stDownloadButton > button:hover {
            background: linear-gradient(135deg, #398B55, #24633B) !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 14px rgba(23, 77, 49, 0.22);
        }

        /* Form input contrast */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        [data-testid="stNumberInput"] input {
            color: #173F2A !important;
            background-color: #FFFFFF !important;
        }

        /* Footer */
        .footer {
            text-align: center;
            color: #5E6E5C;
            padding: 28px 12px 16px 12px;
            font-size: 13px;
            line-height: 1.6;
        }

        /* Containers with borders */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF;
            border-radius: 14px;
            border-color: #DCE8D8;
        }

        /* Floating Kisan Vani Crop Voice Bot (Ringg-style bottom-right launcher & popup) */
        div[data-testid="stElementContainer"]:has(.kv-fab-marker),
        div[data-testid="element-container"]:has(.kv-fab-marker),
        div[data-testid="stElementContainer"]:has(.kv-popup-marker),
        div[data-testid="element-container"]:has(.kv-popup-marker) {
            position: fixed !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
        }

        div[data-testid="stElementContainer"]:has(.kv-fab-marker) + div[data-testid="stElementContainer"],
        div[data-testid="element-container"]:has(.kv-fab-marker) + div[data-testid="element-container"] {
            position: fixed !important;
            bottom: 22px !important;
            right: 24px !important;
            width: auto !important;
            z-index: 99999 !important;
        }

        div[data-testid="stElementContainer"]:has(.kv-fab-marker) + div[data-testid="stElementContainer"] .stButton > button,
        div[data-testid="element-container"]:has(.kv-fab-marker) + div[data-testid="element-container"] .stButton > button {
            width: auto !important;
            min-height: 52px !important;
            padding: 0 22px !important;
            border-radius: 999px !important;
            background: linear-gradient(135deg, #174D31, #2E7D4A) !important;
            border: 2px solid #F4D35E !important;
            box-shadow: 0 10px 26px rgba(15, 45, 28, 0.34) !important;
            font-size: 15px !important;
            letter-spacing: 0.2px;
        }

        div[data-testid="stElementContainer"]:has(.kv-popup-marker) + div[data-testid="stElementContainer"],
        div[data-testid="element-container"]:has(.kv-popup-marker) + div[data-testid="element-container"] {
            position: fixed !important;
            bottom: 84px !important;
            right: 24px !important;
            width: min(360px, calc(100vw - 32px)) !important;
            z-index: 99998 !important;
        }

        div[data-testid="stElementContainer"]:has(.kv-popup-marker) + div[data-testid="stElementContainer"] iframe,
        div[data-testid="element-container"]:has(.kv-popup-marker) + div[data-testid="element-container"] iframe {
            width: 100% !important;
            border: none !important;
            border-radius: 22px !important;
            background: transparent !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def flash(kind: str, message: str) -> None:
    """Queue a transient feedback message that survives ``st.rerun()``."""
    queue = st.session_state.setdefault("_flash_messages", [])
    queue.append((kind, message))


def render_flash() -> None:
    """Render and clear any queued flash messages for the current run."""
    queue = st.session_state.pop("_flash_messages", [])
    for kind, message in queue:
        if kind == "success":
            st.success(message)
        elif kind == "warning":
            st.warning(message)
        elif kind == "error":
            st.error(message)
        else:
            st.info(message)


def render_page_header(title: str, subtitle: str, emoji: str) -> None:
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f'<div class="main-title">{safe_title} <span class="nowrap-emoji">{emoji}</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="subtitle">{safe_sub}</div>',
        unsafe_allow_html=True,
    )


def render_section_title(title: str) -> None:
    st.markdown(
        f'<div class="section-title">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )


def render_footer(tagline: str) -> None:
    safe_tagline = html.escape(tagline)
    st.html(
        f"""
        <div class="footer">
            🌾 Smart Farm Market<br>
            {safe_tagline}
        </div>
        """
    )


def format_inr(amount: float) -> str:
    """Format Indian Rupee amounts with leading minus sign (e.g. ``-₹800.00``)."""
    if amount < 0:
        return f"-₹{abs(amount):,.2f}"
    return f"₹{amount:,.2f}"


def mask_phone(phone: str | None) -> str:
    """Mask all but the last 4 digits of a phone number for display."""
    if not phone:
        return ""
    s = str(phone).strip()
    if len(s) <= 4:
        return "*" * len(s)
    return "*" * (len(s) - 4) + s[-4:]
