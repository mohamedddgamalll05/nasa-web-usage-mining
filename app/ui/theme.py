"""Theme loader — injects NASA Deep Space Analytics CSS into Streamlit."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

_UI_DIR = Path(__file__).resolve().parent


def load_css() -> str:
    parts = ["theme.css", "theme_overrides.css"]
    return "\n".join((_UI_DIR / name).read_text(encoding="utf-8") for name in parts)


def apply_theme() -> None:
    """Inject full NASA deep-space theme (no white surfaces)."""
    st.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)
