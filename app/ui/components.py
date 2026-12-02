"""NASA Deep Space Analytics — reusable UI components."""
from __future__ import annotations

import html

import streamlit as st
import streamlit.components.v1 as components

from .branding import (
    APP_SUBTITLE,
    APP_TITLE,
    NASA_LOGO_URL,
    NASA_LOGO_WIDTH_HERO,
    NASA_LOGO_WIDTH_LOADING,
    NASA_LOGO_WIDTH_SIDEBAR,
    RED_SWOOSH_SVG,
    THEME_NAME,
)


def inject_atmosphere() -> None:
    st.markdown(
        """
        <div class="nasa-space-layer"></div>
        <div class="nasa-nebula"></div>
        <div class="nasa-stars"></div>
        <div class="nasa-stars-dense"></div>
        <div class="nasa-vector-glow"></div>
        <div class="nasa-particles"></div>
        """,
        unsafe_allow_html=True,
    )


def loading_screen() -> None:
    """One-time mission boot screen with NASA logo."""
    if st.session_state.get("_nasa_loaded"):
        return
    components.html(
        f"""
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@600;700&display=swap" rel="stylesheet">
        <div class="nasa-loading-overlay" style="font-family:Inter,sans-serif;">
            <img class="nasa-loading-logo" src="{NASA_LOGO_URL}" alt="NASA" />
            <div class="nasa-loading-title">{html.escape(APP_TITLE)}</div>
            <div class="nasa-loading-sub">{html.escape(APP_SUBTITLE)}</div>
            <div class="nasa-loading-bar"><div class="nasa-loading-bar-fill"></div></div>
        </div>
        <style>
        .nasa-loading-overlay {{
            position:fixed;inset:0;z-index:99999;display:flex;flex-direction:column;
            align-items:center;justify-content:center;background:#000000;
            animation:nasa-boot-fade 0.5s ease 2s forwards;
        }}
        @keyframes nasa-boot-fade {{ to {{ opacity:0;visibility:hidden; }} }}
        .nasa-loading-logo {{ width:{NASA_LOGO_WIDTH_LOADING}px; }}
        .nasa-loading-title {{ font-size:0.85rem;font-weight:700;letter-spacing:0.2em;
            text-transform:uppercase;color:#FFF;margin-bottom:0.35rem; }}
        .nasa-loading-sub {{ font-size:0.75rem;color:#94A3B8;margin-bottom:1.5rem; }}
        .nasa-loading-bar {{ width:200px;height:3px;background:#0F172A;border-radius:2px;overflow:hidden; }}
        .nasa-loading-bar-fill {{ height:100%;
            background:linear-gradient(90deg,#0B3D91,#FC3D21);
            animation:nasa-bar 1.6s ease-in-out forwards; }}
        @keyframes nasa-bar {{ from{{width:0}} to{{width:100%}} }}
        </style>
        """,
        height=0,
    )
    st.session_state["_nasa_loaded"] = True


def sidebar_brand() -> None:
    st.markdown(
        f"""
        <div class="nasa-sidebar-brand">
            <img class="nasa-sidebar-logo" src="{NASA_LOGO_URL}"
                 alt="NASA Logo" width="{NASA_LOGO_WIDTH_SIDEBAR}" />
            <div class="nasa-sidebar-title">{html.escape(APP_TITLE)}</div>
            <div class="nasa-sidebar-sub">{html.escape(APP_SUBTITLE)}</div>
        </div>
        <div class="nasa-sidebar-status">
            <span class="nasa-status-dot"></span>
            <span>SYSTEMS NOMINAL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def dashboard_hero() -> None:
    st.markdown(
        f"""
        <div class="nasa-hero">
            <div class="nasa-hero-inner">
                <img class="nasa-hero-logo" src="{NASA_LOGO_URL}" alt="NASA"
                     width="{NASA_LOGO_WIDTH_HERO}" />
                <div>
                    {RED_SWOOSH_SVG}
                    <h1 class="nasa-hero-title">{html.escape(APP_TITLE)}</h1>
                    <p class="nasa-hero-subtitle">{html.escape(APP_SUBTITLE)}</p>
                    <p class="nasa-hero-tagline">{html.escape(THEME_NAME)} · Jul–Aug 1995 HTTP Logs</p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def mission_header(title: str, subtitle: str, badge: str = "Mission Control") -> None:
    st.markdown(
        f"""
        <div class="nasa-mission-header">
            <div class="nasa-mission-header-left">
                <img class="nasa-mission-logo-sm" src="{NASA_LOGO_URL}" alt="NASA" width="48" />
                <div>
                    <span class="nasa-page-badge">{html.escape(badge)}</span>
                    <h1 class="nasa-page-title">{html.escape(title)}</h1>
                    <p class="nasa-page-subtitle">{html.escape(subtitle)}</p>
                </div>
            </div>
            <div class="nasa-mission-status">
                <span class="nasa-status-dot"></span>
                TELEMETRY ACTIVE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str, badge: str = "Mission Control") -> None:
    mission_header(title, subtitle, badge)


def section_title(text: str) -> None:
    st.markdown(f'<div class="nasa-section-title">{html.escape(text)}</div>', unsafe_allow_html=True)


def telemetry_kpi(
    label: str,
    value: str,
    *,
    icon: str = "◆",
    trend: str | None = None,
    trend_dir: str = "neutral",
    description: str | None = None,
    variant: str = "blue",
    delay_ms: int = 0,
) -> None:
    value_cls = "nasa-telemetry-value"
    card_cls = "nasa-telemetry-card"
    if variant == "red":
        value_cls += " red"
        card_cls += " warn"
    elif variant == "white":
        value_cls += " white"

    trend_html = ""
    if trend:
        trend_html = (
            f'<span class="nasa-telemetry-trend {html.escape(trend_dir)}">'
            f"{html.escape(trend)}</span>"
        )

    desc_html = (
        f'<div class="nasa-telemetry-desc">{html.escape(description)}</div>'
        if description
        else ""
    )

    st.markdown(
        f"""
        <div class="{card_cls}" style="animation-delay:{delay_ms}ms">
            <div class="nasa-telemetry-header">
                <span class="nasa-telemetry-icon">{icon}</span>
                {trend_html}
            </div>
            <div class="{value_cls}">{html.escape(value)}</div>
            <div class="nasa-telemetry-label">{html.escape(label)}</div>
            {desc_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def telemetry_row(cards: list[dict], columns: int | None = None) -> None:
    n = columns or len(cards)
    cols = st.columns(n)
    for col, card, i in zip(cols, cards, range(len(cards))):
        with col:
            telemetry_kpi(
                card["label"],
                card["value"],
                icon=card.get("icon", "◆"),
                trend=card.get("trend"),
                trend_dir=card.get("trend_dir", "neutral"),
                description=card.get("description"),
                variant=card.get("variant", "blue"),
                delay_ms=i * 70,
            )


def animated_telemetry(
    label: str,
    numeric_value: float,
    *,
    icon: str = "◆",
    suffix: str = "",
    decimals: int = 0,
    description: str = "",
) -> None:
    uid = abs(hash(label)) % 10_000_000
    desc = html.escape(description) if description else ""
    components.html(
        f"""
        <div class="nasa-telemetry-card" style="font-family:Inter,sans-serif;padding:1.1rem;
            background:linear-gradient(160deg,rgba(13,21,40,.95),rgba(0,0,0,.95));
            border:1px solid rgba(11,61,145,.35);border-radius:12px;
            box-shadow:0 0 20px rgba(37,99,235,.12);">
            <div style="font-size:1.1rem;margin-bottom:.4rem;">{icon}</div>
            <div id="tv-{uid}" style="font-size:1.55rem;font-weight:800;color:#60A5FA;
                font-variant-numeric:tabular-nums;">0{suffix}</div>
            <div style="font-size:.7rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;
                color:#CBD5E1;margin-top:.35rem;">{html.escape(label)}</div>
            <div style="font-size:.68rem;color:#94A3B8;margin-top:.25rem;">{desc}</div>
        </div>
        <script>
        (function(){{
            const el=document.getElementById('tv-{uid}');
            const t={numeric_value},s='{suffix}',d={decimals},dur=900,t0=performance.now();
            function tick(now){{
                const p=Math.min((now-t0)/dur,1),e=1-Math.pow(1-p,3);
                el.textContent=(t*e).toLocaleString(undefined,{{minimumFractionDigits:d,maximumFractionDigits:d}})+s;
                if(p<1)requestAnimationFrame(tick);
            }}
            requestAnimationFrame(tick);
        }})();
        </script>
        """,
        height=130,
    )


def mission_status_card(title: str, status: str, *, level: str = "ok") -> None:
    cls = "nasa-mission-status" if level == "ok" else "nasa-mission-status warn"
    st.markdown(
        f"""
        <div style="display:flex;gap:1rem;flex-wrap:wrap;margin-bottom:1rem;">
            <div class="{cls}"><span class="nasa-status-dot"></span>{html.escape(status)}</div>
            <div style="font-size:0.75rem;color:#94A3B8;align-self:center;">{html.escape(title)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def navigation_radar(label: str = "Navigation Scan") -> None:
    st.markdown(
        f"""
        <div class="nasa-card">
            <div class="nasa-section-title" style="margin-top:0;border:none;padding:0;">
                {html.escape(label)}
            </div>
            <div class="nasa-radar-wrap">
                <div class="nasa-radar">
                    <div class="nasa-radar-sweep"></div>
                    <div class="nasa-radar-dot"></div>
                </div>
            </div>
            <p style="text-align:center;font-size:0.7rem;color:#94A3B8;margin:0;">
                Real-time path discovery · Markov transition model
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, **kwargs) -> None:
    telemetry_kpi(label, value, description=kwargs.get("delta"), variant=kwargs.get("variant", "blue"))


def kpi_row(cards: list[dict]) -> None:
    telemetry_row(cards)


def animated_kpi(label: str, numeric_value: float, **kwargs) -> None:
    animated_telemetry(label, numeric_value, **kwargs)


def persona_card(name: str, meta: str, body: str, action: str) -> None:
    st.markdown(
        f"""
        <div class="nasa-persona-card">
            <div class="nasa-persona-name">{html.escape(name)}</div>
            <div class="nasa-persona-meta">{html.escape(meta)}</div>
            <div class="nasa-persona-body">{body}</div>
            <div class="nasa-persona-action">▸ {html.escape(action)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_box(text: str) -> None:
    st.markdown(f'<div class="nasa-insight">{text}</div>', unsafe_allow_html=True)


def chart_container_open(title: str | None = None) -> None:
    label = f'<div class="nasa-chart-label">{html.escape(title)}</div>' if title else ""
    st.markdown(f'<div class="nasa-chart-wrap">{label}', unsafe_allow_html=True)


def chart_container_close() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def footer_note(text: str) -> None:
    st.markdown(
        f"""
        <div class="nasa-footer">
            <img src="{NASA_LOGO_URL}" alt="" width="32" style="opacity:0.5;margin-bottom:0.5rem;" /><br/>
            {html.escape(text)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_nav_section(label: str) -> None:
    st.sidebar.markdown(
        f'<div class="nasa-nav-section">{html.escape(label)}</div>',
        unsafe_allow_html=True,
    )
