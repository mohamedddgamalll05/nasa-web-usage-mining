"""Chart rendering helpers — Plotly fallbacks, optional HTML embeds."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.ui.plotly_theme import apply_theme
from src.config import CHARTS_DIR, TRANSITION_MATRIX_PATH

CHART_HEIGHT = 420
LABELS_PATH = TRANSITION_MATRIX_PATH.with_suffix(".labels.json")


@st.cache_data(show_spinner=False, ttl=3600)
def load_transition_matrix() -> tuple[np.ndarray | None, list[str]]:
    if not TRANSITION_MATRIX_PATH.exists() or not LABELS_PATH.exists():
        return None, []
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    return np.load(TRANSITION_MATRIX_PATH), labels


def transition_heatmap_fig(max_labels: int = 15) -> go.Figure | None:
    P, labels = load_transition_matrix()
    if P is None or not len(labels):
        return None
    n = min(max_labels, len(labels))
    P = P[:n, :n]
    labels = labels[:n]
    fig = px.imshow(
        P,
        x=labels,
        y=labels,
        color_continuous_scale=["#020617", "#0B3D91", "#2563EB", "#60A5FA", "#FC3D21"],
        aspect="auto",
        labels=dict(color="P(next|current)"),
    )
    fig.update_layout(title="Category Transition Matrix")
    return apply_theme(fig)


def hourly_from_requests(req: pd.DataFrame) -> go.Figure:
    hourly = req.groupby("hour").size().reset_index(name="count")
    fig = px.bar(hourly, x="hour", y="count", title="Hourly Traffic")
    return apply_theme(fig)


def daily_from_requests(req: pd.DataFrame) -> go.Figure:
    daily = (
        req.groupby(req["timestamp"].dt.date)
        .size()
        .reset_index(name="requests")
        .rename(columns={"timestamp": "date"})
    )
    fig = px.line(daily, x="date", y="requests", title="Daily Traffic")
    return apply_theme(fig)


def status_pie(req: pd.DataFrame, top_n: int = 8) -> go.Figure:
    stc = req["status"].value_counts().head(top_n).reset_index()
    stc.columns = ["status", "count"]
    fig = px.pie(stc, names="status", values="count", hole=0.5, title="HTTP Status Mix")
    return apply_theme(fig)


def method_bar(req: pd.DataFrame) -> go.Figure | None:
    if "method" not in req.columns:
        return None
    mtd = req["method"].value_counts().reset_index()
    mtd.columns = ["method", "count"]
    return apply_theme(px.bar(mtd, x="method", y="count", title="Request Methods"))


def calendar_heatmap_proxy(req: pd.DataFrame) -> go.Figure:
    """Lightweight hour × day-of-week heatmap (replaces heavy pre-built HTML)."""
    tmp = req.copy()
    tmp["dow"] = tmp["timestamp"].dt.dayofweek
    pivot = tmp.groupby(["dow", "hour"]).size().unstack(fill_value=0)
    fig = px.imshow(
        pivot,
        labels=dict(x="Hour", y="Day of Week", color="Requests"),
        color_continuous_scale=["#020617", "#0B3D91", "#60A5FA"],
        aspect="auto",
        title="Traffic Heatmap (Day × Hour)",
    )
    return apply_theme(fig)


def embed_chart_if_allowed(name: str, height: int, allow_embed: bool) -> bool:
    """Load pre-rendered HTML only in Full Analysis mode."""
    if not allow_embed:
        return False
    path = CHARTS_DIR / f"{name}.html"
    if not path.exists():
        return False
    from app import components as ui

    return ui.embed_html(path, path.stem.replace("_", " ").title(), height)
