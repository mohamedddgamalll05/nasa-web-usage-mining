"""Publication-quality Plotly visualizations."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import CHARTS_DIR, COLOR_SEQUENCE, FIGURES_DIR, PLOTLY_TEMPLATE


def _save(fig: go.Figure, name: str) -> Path:
    path_html = CHARTS_DIR / f"{name}.html"
    fig.write_html(str(path_html), include_plotlyjs="cdn")
    return path_html


def hourly_traffic(requests: pd.DataFrame, title: str = "Hourly Request Volume") -> go.Figure:
    hourly = requests.groupby("hour").size().reset_index(name="requests")
    fig = px.bar(
        hourly,
        x="hour",
        y="requests",
        color_discrete_sequence=[COLOR_SEQUENCE[0]],
        template=PLOTLY_TEMPLATE,
        title=title,
        labels={"hour": "Hour of Day (ET)", "requests": "HTTP Requests"},
    )
    fig.update_layout(
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        font=dict(color="#fafafa"),
    )
    return fig


def status_distribution(requests: pd.DataFrame) -> go.Figure:
    sc = requests["status"].value_counts().reset_index()
    sc.columns = ["status", "count"]
    fig = px.pie(
        sc,
        names="status",
        values="count",
        hole=0.45,
        color_discrete_sequence=COLOR_SEQUENCE,
        template=PLOTLY_TEMPLATE,
        title="HTTP Status Code Distribution",
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


def top_urls_chart(pages: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        pages.head(15),
        x="requests",
        y="url",
        orientation="h",
        color="requests",
        color_continuous_scale="Viridis",
        template=PLOTLY_TEMPLATE,
        title="Top Requested Resources",
    )
    fig.update_layout(yaxis=dict(autorange="reversed"), showlegend=False)
    return fig


def session_duration_violin(features: pd.DataFrame) -> go.Figure:
    sample = features.sample(min(8000, len(features)), random_state=42)
    fig = px.violin(
        sample,
        y="duration_sec",
        box=True,
        points=False,
        color_discrete_sequence=[COLOR_SEQUENCE[2]],
        template=PLOTLY_TEMPLATE,
        title="Session Duration Distribution (seconds)",
    )
    return fig


def cluster_scatter(
    df: pd.DataFrame,
    x: str = "pca_1",
    y: str = "pca_2",
    color: str = "cluster",
    title: str = "Session Clusters (PCA projection)",
) -> go.Figure:
    sample = df.sample(min(6000, len(df)), random_state=42).copy()
    sample[color] = sample[color].astype(str)
    fig = px.scatter(
        sample,
        x=x,
        y=y,
        color=color,
        opacity=0.65,
        color_discrete_sequence=COLOR_SEQUENCE,
        template=PLOTLY_TEMPLATE,
        title=title,
    )
    return fig


def tsne_plot(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df,
        x="tsne_1",
        y="tsne_2",
        color=df["cluster"].astype(str),
        color_discrete_sequence=COLOR_SEQUENCE,
        template=PLOTLY_TEMPLATE,
        title="t-SNE Embedding of Session Behavior",
    )
    return fig


def transition_heatmap(matrix: np.ndarray, labels: list[str]) -> go.Figure:
    fig = go.Figure(
        data=go.Heatmap(
            z=matrix,
            x=labels,
            y=labels,
            colorscale="Viridis",
            colorbar=dict(title="P(next|current)"),
        )
    )
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Markov Transition Matrix — Page Categories",
        xaxis_title="Next state",
        yaxis_title="Current state",
        height=650,
    )
    return fig


def rules_network(rules: pd.DataFrame, max_rules: int = 15) -> go.Figure:
    """Simple association rule visualization."""
    subset = rules.head(max_rules)
    edges = []
    for _, r in subset.iterrows():
        for a in r["antecedents"]:
            for c in r["consequents"]:
                edges.append((str(a), str(c), r["lift"]))
    nodes = sorted({n for e in edges for n in (e[0], e[1])})
    idx = {n: i for i, n in enumerate(nodes)}
    x = [np.cos(2 * np.pi * i / len(nodes)) for i in range(len(nodes))]
    y = [np.sin(2 * np.pi * i / len(nodes)) for i in range(len(nodes))]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="markers+text",
            text=nodes,
            textposition="top center",
            marker=dict(size=18, color=COLOR_SEQUENCE[0]),
        )
    )
    for a, c, lift in edges:
        fig.add_annotation(
            x=x[idx[c]],
            y=y[idx[c]],
            ax=x[idx[a]],
            ay=y[idx[a]],
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=2,
            opacity=min(1.0, 0.3 + lift / 10),
        )
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Association Rule Network (lift-weighted)",
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=600,
    )
    return fig


def sankey_navigation(
    sessions: pd.DataFrame,
    max_flows: int = 25,
    max_sessions: int = 50_000,
) -> go.Figure:
    """Sankey for top category transitions."""
    sess_ids = sessions["session_id"].drop_duplicates()
    if len(sess_ids) > max_sessions:
        sess_ids = sess_ids.sample(max_sessions, random_state=42)
    subset = sessions[sessions["session_id"].isin(sess_ids)]
    pairs = []
    for _, g in subset.groupby("session_id"):
        seq = g.sort_values("request_order")["page_category"].tolist()
        pairs.extend(zip(seq, seq[1:]))
    flow = pd.Series(pairs).value_counts().head(max_flows)
    labels = sorted({n for pair in flow.index for n in pair})
    idx = {l: i for i, l in enumerate(labels)}
    fig = go.Figure(
        data=[
            go.Sankey(
                node=dict(
                    pad=15,
                    thickness=18,
                    label=labels,
                    color=COLOR_SEQUENCE[: len(labels)],
                ),
                link=dict(
                    source=[idx[p[0]] for p in flow.index],
                    target=[idx[p[1]] for p in flow.index],
                    value=flow.values.tolist(),
                ),
            )
        ]
    )
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Navigation Flow — Top Category Transitions",
        height=650,
    )
    return fig


def save_all_charts(fig: go.Figure, name: str) -> Path:
    return _save(fig, name)
