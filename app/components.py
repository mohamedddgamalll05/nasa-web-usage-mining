"""Reusable NASA-themed UI components."""
from __future__ import annotations

import html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from app.theme import logo_path
from app.ui import (
    footer_note,
    glow_line_chart,
    insight_box,
    persona_card,
    section_title,
    telemetry_kpi,
    telemetry_row,
)
from app.ui.plotly_theme import apply_theme

APP_TITLE = "NASA Web Usage Analytics"
APP_SUBTITLE = "Web Usage Mining & User Navigation Pattern Discovery"
APP_SUBTITLE_LONG = "Exploring User Navigation Across Digital Space · NASA HTTP Logs Jul–Aug 1995"

CHART_HEIGHT = 420
_chart_id = 0


def _next_chart_key(prefix: str = "plotly") -> str:
    global _chart_id
    _chart_id += 1
    return f"{prefix}_{_chart_id}"


def render_sidebar_logo() -> None:
    path = logo_path()
    st.sidebar.markdown('<div class="sidebar-logo-wrap">', unsafe_allow_html=True)
    if path.exists():
        st.sidebar.image(str(path), width=88)
    else:
        st.sidebar.warning("Place transparent logo at assets/nasa_logo.png")
    st.sidebar.markdown(
        f"""
        <div class="nasa-sidebar-title" style="text-align:center;font-size:0.68rem;
            font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:#FFF;">
            {html.escape(APP_TITLE)}
        </div>
        <div class="nasa-sidebar-sub" style="text-align:center;font-size:0.58rem;
            color:#94A3B8;margin-top:0.25rem;line-height:1.35;padding:0 0.5rem 0.5rem;">
            {html.escape(APP_SUBTITLE_LONG)}
        </div>""",
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("</div>", unsafe_allow_html=True)


def page_header(title: str, subtitle: str, badge: str = "Mission Control") -> None:
    path = logo_path()
    logo_html = ""
    if path.exists():
        import base64
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        logo_html = (
            f'<img class="nasa-mission-logo-sm nasa-logo-transparent" '
            f'src="data:image/png;base64,{b64}" width="48" alt="NASA" />'
        )
    st.markdown(
        f"""
        <div class="nasa-mission-header">
            <div class="nasa-mission-header-left">
                {logo_html}
                <div>
                    <span class="nasa-page-badge">{html.escape(badge)}</span>
                    <h1 class="nasa-page-title">{html.escape(title)}</h1>
                    <p class="nasa-page-subtitle">{html.escape(subtitle)}</p>
                </div>
            </div>
            <div class="nasa-mission-status">
                <span class="nasa-status-dot"></span> TELEMETRY ACTIVE
            </div>
        </div>
        <div class="nasa-section-divider"></div>
        """,
        unsafe_allow_html=True,
    )


def chart_heading(title: str, subtitle: str = "") -> None:
    sub = f'<div class="nasa-chart-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="nasa-chart-heading">{html.escape(title)}{sub}</div>',
        unsafe_allow_html=True,
    )


def render_plotly(fig, height: int = CHART_HEIGHT, key: str | None = None) -> None:
    if fig is None:
        return
    fig = apply_theme(fig)
    fig.update_layout(
        height=height,
        margin=dict(l=52, r=28, t=44, b=48),
        autosize=True,
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False},
        key=key or _next_chart_key(),
    )


def embed_html(path: Path, title: str, height: int = CHART_HEIGHT) -> bool:
    if not path.exists():
        return False
    chart_heading(title)
    st.markdown('<div class="nasa-embed-shell">', unsafe_allow_html=True)
    components.html(path.read_text(encoding="utf-8"), height=height, scrolling=False)
    st.markdown("</div>", unsafe_allow_html=True)
    return True


def insight_card(title: str, body: str) -> None:
    st.markdown(
        f"""
        <div class="nasa-insight-card">
            <div class="nasa-insight-card-title">{html.escape(title)}</div>
            <div class="nasa-insight-card-body">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_action(title: str, meaning: str, action: str) -> None:
    insight_card(
        title,
        f"<b>What this means:</b> {meaning}<br><b>Recommended action:</b> {action}",
    )


def dataframe_preview(df, label: str = "Preview", max_rows: int = 100) -> None:
    if df is None or (hasattr(df, "empty") and df.empty):
        return
    section_title(label)
    show = df.head(max_rows)
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.caption(f"Showing {len(show):,} of {len(df):,} rows · download pipeline outputs for full export.")


def hero_overview() -> None:
    path = logo_path()
    st.markdown('<div class="nasa-hero">', unsafe_allow_html=True)
    c1, c2 = st.columns([1, 3])
    with c1:
        if path.exists():
            st.image(str(path), width=110)
    with c2:
        st.markdown(
            f"""
            <h1 class="nasa-hero-title">{html.escape(APP_TITLE)}</h1>
            <p class="nasa-hero-subtitle">{html.escape(APP_SUBTITLE)}</p>
            <p class="nasa-hero-tagline">{html.escape(APP_SUBTITLE_LONG)}</p>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


# Legacy aliases
plotly_chart = render_plotly
chart_card = chart_heading
chart_card_end = lambda: None

__all__ = [
    "APP_TITLE",
    "CHART_HEIGHT",
    "chart_heading",
    "dataframe_preview",
    "embed_html",
    "footer_note",
    "glow_line_chart",
    "hero_overview",
    "insight_action",
    "insight_box",
    "insight_card",
    "page_header",
    "persona_card",
    "render_plotly",
    "render_sidebar_logo",
    "section_title",
    "telemetry_kpi",
    "telemetry_row",
]
