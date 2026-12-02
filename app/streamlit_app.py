"""
NASA Deep Space Analytics — Web Usage Mining Dashboard
"""
from __future__ import annotations

import sys
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import pages  # noqa: E402
from app.components import footer_note, render_sidebar_logo  # noqa: E402
from app.theme import apply_theme  # noqa: E402
from app.ui.components import inject_atmosphere  # noqa: E402
from app.utils import PERF_SAMPLES, bundle_for_page, default_prefs, pipeline_ready  # noqa: E402
from src.log_parser import iter_parsed_lines  # noqa: E402

st.set_page_config(
    page_title="NASA Web Usage Analytics",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
inject_atmosphere()

NAV_PAGES = [
    "Mission Overview",
    "Traffic Analytics",
    "User Behavior",
    "Session Analysis",
    "Navigation Flow",
    "Association Rules",
    "Sequential Patterns",
    "User Segmentation",
    "Recommendation Engine",
    "Model Evaluation",
    "Deployment & Insights",
]

ROUTES = {
    "Mission Overview": pages.page_mission_overview,
    "Traffic Analytics": pages.page_traffic,
    "User Behavior": pages.page_user_behavior,
    "Session Analysis": pages.page_session_analysis,
    "Navigation Flow": pages.page_navigation_flow,
    "Association Rules": pages.page_association_rules,
    "Sequential Patterns": pages.page_sequential_patterns,
    "User Segmentation": pages.page_user_segmentation,
    "Recommendation Engine": pages.page_recommendations,
    "Model Evaluation": pages.page_model_evaluation,
    "Deployment & Insights": pages.page_deployment_insights,
}


def _sidebar_prefs(perf_mode: str) -> dict:
    prefs = default_prefs(perf_mode)
    prefs["top_urls"] = st.sidebar.slider("Top URLs", 5, 30, prefs["top_urls"])
    prefs["top_rules"] = st.sidebar.slider("Top Rules", 5, 30, prefs["top_rules"])
    prefs["top_paths"] = st.sidebar.slider("Top Paths", 5, 25, prefs["top_paths"])
    prefs["top_users"] = st.sidebar.slider("Top Users", 5, 25, prefs["top_users"])
    prefs["max_sankey"] = st.sidebar.slider(
        "Max Sankey nodes (0=off)",
        0,
        20,
        prefs["max_sankey"],
        help="Pre-rendered Sankey HTML only in Full Analysis; 0 disables heavy embeds.",
    )
    return prefs


def _upload_panel() -> None:
    with st.sidebar.expander("Upload log sample", expanded=False):
        f = st.file_uploader("Combined log file", type=["log", "txt"])
        if f:
            with st.spinner("Parsing upload…"):
                lines = []
                for i, line in enumerate(StringIO(f.read().decode("utf-8", errors="replace"))):
                    if i >= 50_000:
                        break
                    lines.append(line)
                with NamedTemporaryFile(mode="w", delete=False, suffix=".log", encoding="utf-8") as tmp:
                    tmp.writelines(lines)
                    tmp_path = Path(tmp.name)
                rows = list(iter_parsed_lines(tmp_path, max_rows=50_000))
            if rows:
                df = pd.DataFrame(rows)
                st.success(f"Parsed {len(df):,} rows (preview)")
                st.dataframe(df.head(50), use_container_width=True, hide_index=True)
                st.download_button("Download CSV", df.to_csv(index=False), "parsed_sample.csv")


def render_sidebar() -> tuple[str, dict]:
    render_sidebar_logo()
    st.sidebar.markdown('<div class="nasa-nav-section">Mission Modules</div>', unsafe_allow_html=True)
    page = st.sidebar.radio("nav", NAV_PAGES, label_visibility="collapsed", key="main_nav")

    st.sidebar.markdown('<div class="nasa-nav-section">Performance</div>', unsafe_allow_html=True)
    perf = st.sidebar.selectbox("Performance Mode", list(PERF_SAMPLES.keys()), index=1)
    prefs = _sidebar_prefs(perf)

    st.sidebar.divider()
    _upload_panel()
    st.sidebar.caption("🟢 Artifacts online" if pipeline_ready() else "🔴 Run pipeline first")
    st.sidebar.caption("`python run_pipeline.py`")
    return page, perf, prefs


def main() -> None:
    page, perf_mode, prefs = render_sidebar()

    with st.spinner("Preparing optimized chart data…"):
        data = bundle_for_page(page, perf_mode, prefs)

    ROUTES[page](data)
    footer_note("NASA Web Usage Analytics · Deep Space · CRISP-DM Research Platform")


if __name__ == "__main__":
    main()
