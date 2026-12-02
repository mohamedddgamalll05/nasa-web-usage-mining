"""BONUS 3 — Advanced visualization package."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler

from .config import COLOR_SEQUENCE, PLOTLY_TEMPLATE
from .visualization import save_all_charts


def _layout(fig: go.Figure, title: str, subtitle: str = "") -> go.Figure:
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title=dict(text=f"<b>{title}</b><br><sup>{subtitle}</sup>", x=0.02),
        paper_bgcolor="#0e1117",
        plot_bgcolor="#161b22",
        font=dict(color="#e6edf3"),
        margin=dict(t=80),
    )
    return fig


def traffic_calendar_heatmap(requests: pd.DataFrame) -> go.Figure:
    req = requests.copy()
    req["date"] = req["timestamp"].dt.date.astype(str)
    req["hour"] = req["timestamp"].dt.hour
    pivot = req.groupby(["date", "hour"]).size().unstack(fill_value=0)
    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale="Viridis",
            colorbar=dict(title="Requests"),
        )
    )
    return _layout(
        fig,
        "Traffic Calendar Heatmap",
        "Business: plan capacity & campaigns around peak date-hour cells",
    )


def session_duration_heatmap(features: pd.DataFrame) -> go.Figure:
    f = features.copy()
    f["dur_bin"] = pd.cut(f["duration_sec"], bins=8)
    f["req_bin"] = pd.cut(f["n_requests"], bins=8)
    pivot = pd.crosstab(f["dur_bin"], f["req_bin"])
    fig = go.Figure(
        data=go.Heatmap(z=pivot.values, x=[str(c) for c in pivot.columns], y=[str(i) for i in pivot.index])
    )
    return _layout(fig, "Session Duration vs Request Count", "Identify micro vs macro sessions")


def behavior_heatmap(features: pd.DataFrame, cols: list[str]) -> go.Figure:
    sample = features[cols].fillna(0)
    corr = sample.corr()
    fig = go.Figure(
        data=go.Heatmap(
            z=corr.values,
            x=corr.columns,
            y=corr.columns,
            zmid=0,
            colorscale="RdBu",
        )
    )
    return _layout(fig, "User Behavior Feature Correlation", "Guides feature selection & redundancy")


def navigation_funnel(sessions: pd.DataFrame, max_depth: int = 5) -> go.Figure:
    stages = []
    for d in range(1, max_depth + 1):
        n = sessions[sessions["request_order"] == d]["session_id"].nunique()
        stages.append((f"Step {d}", n))
    if not stages:
        stages = [("Entry", 0)]
    fig = go.Figure(go.Funnel(y=[s[0] for s in stages], x=[s[1] for s in stages]))
    return _layout(fig, "Navigation Funnel", "Drop-off between successive page views")


def page_transition_network(P: np.ndarray, labels: list[str], threshold: float = 0.05) -> go.Figure:
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = np.cos(angles)
    y = np.sin(angles)
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(x=x, y=y, mode="markers+text", text=labels, textposition="top center")
    )
    for i, a in enumerate(labels):
        for j, b in enumerate(labels):
            if P[i, j] >= threshold:
                fig.add_annotation(
                    x=x[j], y=y[j], ax=x[i], ay=y[i], xref="x", yref="y",
                    axref="x", ayref="y", showarrow=True, opacity=float(P[i, j]),
                )
    fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False))
    return _layout(fig, "Page Transition Network", "Edges weighted by Markov probability")


def chord_diagram(P: np.ndarray, labels: list[str]) -> go.Figure:
    """Chord-style visualization via heatmap (stable for Streamlit)."""
    fig = go.Figure(
        data=go.Heatmap(
            z=P, x=labels, y=labels, colorscale="Plasma",
            colorbar=dict(title="Transition prob."),
        )
    )
    return _layout(fig, "Chord-Style Page Transition Matrix", "Symmetric view of navigation flow")


def user_journey_sankey(sessions: pd.DataFrame, max_sessions: int = 30_000) -> go.Figure:
    from .visualization import sankey_navigation
    return sankey_navigation(sessions, max_sessions=max_sessions)


def model_comparison_radar(comp: dict) -> go.Figure:
    """Radar chart for clustering algorithms (normalized metrics)."""
    cl = comp.get("clustering", [])
    if not cl:
        return go.Figure()
    df = pd.DataFrame(cl)
    metrics = ["silhouette", "runtime_sec"]
    fig = go.Figure()
    for _, row in df.iterrows():
        sil = row.get("silhouette") or 0
        rt = 1 / (1 + row.get("runtime_sec", 1))
        fig.add_trace(
            go.Scatterpolar(
                r=[sil, rt, 0.7 if row["interpretability"] == "High" else 0.4, 0.8],
                theta=["Silhouette", "Speed", "Interpretability", "Business Fit"],
                fill="toself",
                name=row["algorithm"],
            )
        )
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 1])))
    return _layout(fig, "Clustering Algorithm Comparison", "Multi-criteria trade-off view")


def model_comparison_bars(assoc: list, clustering: list) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Association Runtime", "Cluster Silhouette"))
    if assoc:
        a = pd.DataFrame(assoc)
        fig.add_trace(go.Bar(x=a["algorithm"], y=a["runtime_sec"], name="Runtime"), row=1, col=1)
    if clustering:
        c = pd.DataFrame(clustering)
        fig.add_trace(
            go.Bar(x=c["algorithm"], y=c["silhouette"], name="Silhouette"), row=1, col=2
        )
    return _layout(fig, "Model Performance Dashboard", "BONUS 1 — paper vs extended methods")


def pca_scatter(X: np.ndarray, labels: np.ndarray, feature_names: list[str]) -> go.Figure:
    pca = PCA(n_components=2, random_state=42)
    emb = pca.fit_transform(X)
    fig = px.scatter(
        x=emb[:, 0], y=emb[:, 1], color=labels.astype(str),
        labels={"x": "PC1", "y": "PC2", "color": "Cluster"},
        color_discrete_sequence=COLOR_SEQUENCE, template=PLOTLY_TEMPLATE,
    )
    return _layout(fig, "PCA Cluster Visualization", f"Explained variance: {pca.explained_variance_ratio_.sum():.1%}")


def tsne_scatter(X: np.ndarray, labels: np.ndarray) -> go.Figure:
    n = min(4000, len(X))
    idx = np.random.default_rng(42).choice(len(X), n, replace=False)
    tsne = TSNE(n_components=2, perplexity=30, random_state=42, init="pca")
    emb = tsne.fit_transform(X[idx])
    fig = px.scatter(
        x=emb[:, 0], y=emb[:, 1], color=labels[idx].astype(str),
        color_discrete_sequence=COLOR_SEQUENCE, template=PLOTLY_TEMPLATE,
    )
    return _layout(fig, "t-SNE Embedding", "Non-linear structure of behavior")


def umap_scatter(X: np.ndarray, labels: np.ndarray) -> go.Figure:
    n = min(4000, len(X))
    idx = np.random.default_rng(42).choice(len(X), n, replace=False)
    try:
        from umap.umap_ import UMAP
        reducer = UMAP(n_components=2, random_state=42)
        emb = reducer.fit_transform(X[idx])
        title = "UMAP Embedding"
    except (ImportError, Exception):
        pca = PCA(n_components=2)
        emb = pca.fit_transform(X[idx])
        title = "UMAP (PCA fallback — install umap-learn)"
    fig = px.scatter(
        x=emb[:, 0], y=emb[:, 1], color=labels[idx].astype(str),
        color_discrete_sequence=COLOR_SEQUENCE, template=PLOTLY_TEMPLATE,
    )
    return _layout(fig, title, "Density-preserving view of session segments")


def markov_graph(P: np.ndarray, labels: list[str]) -> go.Figure:
    return page_transition_network(P, labels, threshold=0.08)


def save_bonus_charts(
    requests: pd.DataFrame,
    sessions: pd.DataFrame,
    features: pd.DataFrame,
    P: np.ndarray,
    labels: list[str],
    X: np.ndarray,
    cluster_labels: np.ndarray,
    model_comp: dict,
    feature_cols: list[str],
) -> list[str]:
    saved = []
    charts = [
        ("traffic_calendar", traffic_calendar_heatmap(requests)),
        ("session_duration_heatmap", session_duration_heatmap(features)),
        ("behavior_correlation", behavior_heatmap(features, feature_cols[:10])),
        ("navigation_funnel", navigation_funnel(sessions)),
        ("page_transition_network", page_transition_network(P, labels)),
        ("chord_transitions", chord_diagram(P, labels)),
        ("user_journey_sankey", user_journey_sankey(sessions)),
        ("model_comparison_bars", model_comparison_bars(
            model_comp.get("association", []), model_comp.get("clustering", [])
        )),
        ("model_comparison_radar", model_comparison_radar(model_comp)),
        ("pca_clusters", pca_scatter(X, cluster_labels, feature_cols)),
        ("tsne_clusters", tsne_scatter(X, cluster_labels)),
        ("umap_clusters", umap_scatter(X, cluster_labels)),
        ("markov_network", markov_graph(P, labels)),
    ]
    for name, fig in charts:
        try:
            save_all_charts(fig, name)
            saved.append(name)
        except Exception:
            pass
    return saved
