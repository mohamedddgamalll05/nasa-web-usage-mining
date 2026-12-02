"""Plotly mission telemetry styling."""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

from .colors import (
    NASA_BLUE,
    NASA_BLUE_BRIGHT,
    NASA_BLUE_ELECTRIC,
    NASA_RED,
    PLOTLY_COLORS,
    PLOTLY_LAYOUT,
)

pio.templates["nasa_deep_space"] = go.layout.Template(layout=go.Layout(**PLOTLY_LAYOUT))
pio.templates.default = "nasa_deep_space"


def apply_theme(fig: go.Figure, title: str | None = None) -> go.Figure:
    fig.update_layout(**PLOTLY_LAYOUT)
    if title:
        fig.update_layout(
            title=dict(text=title, x=0, xanchor="left", font=dict(size=15, color="#FFFFFF")),
        )
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="#0A1020",
            bordercolor="rgba(11, 61, 145, 0.45)",
            font=dict(color="#E2E8F0", size=12),
        ),
        modebar=dict(bgcolor="rgba(0,0,0,0)", color="#60A5FA", activecolor="#FC3D21"),
    )
    for i, trace in enumerate(fig.data):
        color = PLOTLY_COLORS[i % len(PLOTLY_COLORS)]
        if trace.type in ("scatter", "scattergl"):
            fig.update_traces(
                line=dict(color=color, width=2.5),
                marker=dict(color=color, size=5),
                selector=i,
            )
        elif trace.type == "bar":
            fig.update_traces(
                marker=dict(color=color, line=dict(width=0)),
                selector=i,
            )
    return fig


def glow_line_chart(df, x: str, y: str, title: str, color: str = NASA_BLUE_BRIGHT) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df[x],
            y=df[y],
            mode="lines",
            line=dict(color=color, width=2),
            fill="tozeroy",
            fillcolor="rgba(11, 61, 145, 0.15)",
            name=y,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df[x],
            y=df[y],
            mode="lines",
            line=dict(color=NASA_BLUE_ELECTRIC, width=5),
            opacity=0.12,
            showlegend=False,
            hoverinfo="skip",
        )
    )
    return apply_theme(fig, title)


def telemetry_color_scale() -> list:
    return [NASA_BLUE, NASA_BLUE_BRIGHT, NASA_BLUE_ELECTRIC, NASA_RED]
