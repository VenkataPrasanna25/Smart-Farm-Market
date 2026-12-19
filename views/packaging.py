"""Bags & Packaging catalog and cost estimator view."""

from __future__ import annotations

import math
from typing import Callable

import streamlit as st

from i18n import (
    BAG_CATALOG,
    display_bag,
    display_bag_description,
    display_unit,
    t,
)
from ui import format_inr, render_footer, render_page_header, render_section_title


def render(navigate_to: Callable[[str], None]) -> None:
    render_page_header(t("packaging_title"), t("packaging_subtitle"), "🛍️")

    render_section_title(t("available_packaging"))
    bag_keys = list(BAG_CATALOG.keys())
    cols = st.columns(3)

    for idx, bag_key in enumerate(bag_keys):
        meta = BAG_CATALOG[bag_key]
        cap = float(meta["capacity"])  # type: ignore[arg-type]
        price = float(meta["price"])  # type: ignore[arg-type]
        with cols[idx % 3]:
            with st.container(border=True):
                st.subheader(f"🛍️ {display_bag(bag_key, count=2)}")
                st.write(display_bag_description(bag_key))
                m1, m2 = st.columns(2)
                m1.metric(t("capacity"), f"{cap:g} {display_unit('Kg')}")
                m2.metric(
                    t("est_price"),
                    f"₹{price:g} / {t('per_bag')}",
                )

    st.divider()
    render_section_title(t("packaging_calc"))

    col1, col2 = st.columns(2)
    with col1:
        selected_bag = st.selectbox(
            t("select_packaging"),
            bag_keys,
            format_func=lambda k: display_bag(k, count=2),
            key="selected_packaging_type",
        )
        crop_qty_kg = st.number_input(
            t("total_crop_qty_kg"),
            min_value=1.0,
            value=100.0,
            step=10.0,
            key="pack_crop_quantity",
        )

    sel_meta = BAG_CATALOG[selected_bag]
    with col2:
        bag_capacity = st.number_input(
            t("bag_capacity_kg"),
            min_value=1.0,
            value=float(sel_meta["capacity"]),  # type: ignore[arg-type]
            step=1.0,
            key=f"pack_capacity_{selected_bag}",
        )
        bag_price = st.number_input(
            t("price_per_bag"),
            min_value=0.0,
            value=float(sel_meta["price"]),  # type: ignore[arg-type]
            step=1.0,
            key=f"pack_price_{selected_bag}",
        )

    bags_needed = math.ceil(crop_qty_kg / bag_capacity)
    total_cost = bags_needed * bag_price
    unused_capacity = (bags_needed * bag_capacity) - crop_qty_kg

    st.divider()
    render_section_title(t("your_pack_estimate"))

    e1, e2, e3 = st.columns(3)
    e1.metric(t("bags_required"), f"{bags_needed}")
    e2.metric(t("total_pack_cost"), format_inr(total_cost))
    e3.metric(t("unused_capacity"), f"{unused_capacity:,.2f} {display_unit('Kg')}")

    bag_label = display_bag(selected_bag, count=bags_needed)
    st.success(
        t(
            "pack_summary",
            count=bags_needed,
            bag=bag_label,
            qty=f"{crop_qty_kg:,.2f}",
        )
    )
    st.caption(t("pack_caption"))

    st.divider()
    render_section_title(t("pack_guide"))
    for bag_key in bag_keys:
        st.markdown(
            f"- **{display_bag(bag_key, count=2)}:** {display_bag_description(bag_key)}"
        )

    st.write("")
    if st.button(t("back_home"), key="packaging_back_home"):
        navigate_to("home")
        st.rerun()
    render_footer(t("footer_tagline"))
