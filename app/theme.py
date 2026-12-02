"""NASA Deep Space Analytics — theme injection (background + CSS)."""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from app.ui.theme import load_css as _load_ui_css

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
ASSETS = PROJECT_ROOT / "assets"
NASA_LOGO = ASSETS / "nasa_logo.png"
SPACE_BG = ASSETS / "space_background.jpg"


def _b64(path: Path) -> str | None:
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode("ascii")
    return None


def background_css() -> str:
    """Starfield JPEG + dark navy overlay — no white anywhere."""
    b64 = _b64(SPACE_BG)
    if b64:
        bg = (
            f'linear-gradient(rgba(2, 6, 23, 0.78), rgba(5, 8, 22, 0.88)), '
            f'url("data:image/jpeg;base64,{b64}")'
        )
    else:
        bg = "linear-gradient(180deg, #020617 0%, #050816 50%, #000000 100%)"
    return f"""
    .stApp {{
        background: {bg} !important;
        background-size: cover !important;
        background-attachment: fixed !important;
        background-position: center center !important;
    }}
  [data-testid="stAppViewContainer"] {{
        background: transparent !important;
    }}
    """


def logo_blend_css() -> str:
    return """
    .sidebar-logo-wrap img,
    .nasa-logo-transparent {
        mix-blend-mode: screen;
        filter: drop-shadow(0 0 12px rgba(37, 99, 235, 0.35));
    }
    .sidebar-logo-wrap {
        text-align: center;
        padding: 0.5rem 0 0.75rem;
        margin-bottom: 0.25rem;
        border-bottom: 1px solid rgba(37, 99, 235, 0.28);
    }
    """


def apply_theme() -> None:
    st.markdown(
        f"<style>{_load_ui_css()}{background_css()}{logo_blend_css()}</style>",
        unsafe_allow_html=True,
    )


def logo_path() -> Path:
    return NASA_LOGO
