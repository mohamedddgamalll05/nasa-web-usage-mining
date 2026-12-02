"""User/session clustering with evaluation and explainability."""
from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.manifold import TSNE
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)

from .config import CLUSTER_LABELS_PATH, MODELS_DIR, N_CLUSTERS_RANGE, RANDOM_STATE


FEATURE_COLS = [
    "n_requests",
    "n_unique_urls",
    "n_unique_categories",
    "duration_sec",
    "total_bytes",
    "pct_images",
    "pct_success",
    "requests_per_min",
    "depth",
    "revisit_ratio",
]


def _clustering_features(features: pd.DataFrame) -> np.ndarray:
    return features[FEATURE_COLS].fillna(0).values


def evaluate_kmeans(X: np.ndarray) -> pd.DataFrame:
    rows = []
    for k in N_CLUSTERS_RANGE:
        if k >= len(X):
            break
        km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = km.fit_predict(X)
        rows.append(
            {
                "algorithm": "KMeans",
                "n_clusters": k,
                "silhouette": silhouette_score(X, labels),
                "davies_bouldin": davies_bouldin_score(X, labels),
                "calinski_harabasz": calinski_harabasz_score(X, labels),
                "inertia": km.inertia_,
            }
        )
    return pd.DataFrame(rows)


def fit_best_kmeans(X: np.ndarray, n_clusters: int | None = None) -> tuple[KMeans, np.ndarray, pd.DataFrame]:
    eval_df = evaluate_kmeans(X)
    if n_clusters is None:
        n_clusters = int(eval_df.loc[eval_df["silhouette"].idxmax(), "n_clusters"])
    km = KMeans(n_clusters=n_clusters, random_state=RANDOM_STATE, n_init=10)
    labels = km.fit_predict(X)
    return km, labels, eval_df


def fit_dbscan(X: np.ndarray, eps: float = 0.8, min_samples: int = 15) -> tuple[DBSCAN, np.ndarray]:
    db = DBSCAN(eps=eps, min_samples=min_samples)
    labels = db.fit_predict(X)
    return db, labels


def fit_hierarchical(X: np.ndarray, n_clusters: int = 4) -> tuple[AgglomerativeClustering, np.ndarray]:
    hc = AgglomerativeClustering(n_clusters=n_clusters)
    labels = hc.fit_predict(X)
    return hc, labels


def cluster_personas(features: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """Interpretable cluster profiles for business stakeholders."""
    tmp = features.copy()
    tmp["cluster"] = labels
    profile = (
        tmp.groupby("cluster")[FEATURE_COLS + ["bounce"]]
        .mean()
        .round(3)
    )
    profile["sessions"] = tmp.groupby("cluster").size()
    profile["persona"] = profile.apply(_label_persona, axis=1)
    return profile.reset_index()


def _label_persona(row: pd.Series) -> str:
    if row.get("bounce", 0) > 0.5:
        return "Bounce / single-hit visitors"
    if row["n_requests"] > 15:
        return "Deep explorers"
    if row["pct_images"] > 0.6:
        return "Media-heavy browsers"
    if row["duration_sec"] < 60 and row["n_requests"] <= 3:
        return "Quick scanners"
    return "Standard navigators"


def add_tsne(features: pd.DataFrame, X: np.ndarray, perplexity: float = 30) -> pd.DataFrame:
    n = min(5000, len(X))
    idx = np.random.default_rng(RANDOM_STATE).choice(len(X), size=n, replace=False)
    tsne = TSNE(
        n_components=2,
        perplexity=min(perplexity, max(5, n // 50)),
        random_state=RANDOM_STATE,
        init="pca",
        learning_rate="auto",
    )
    emb = tsne.fit_transform(X[idx])
    out = features.iloc[idx].copy()
    out["tsne_1"] = emb[:, 0]
    out["tsne_2"] = emb[:, 1]
    return out


def save_cluster_results(features: pd.DataFrame, labels: np.ndarray, model: Any) -> pd.DataFrame:
    out = features.copy()
    out["cluster"] = labels
    out.to_parquet(CLUSTER_LABELS_PATH, index=False)
    import joblib

    joblib.dump(model, MODELS_DIR / "kmeans_model.joblib")
    return out


def shap_cluster_summary(
    X: np.ndarray,
    labels: np.ndarray,
    feature_names: list[str] | None = None,
) -> pd.DataFrame | None:
    """Feature importance via SHAP or between-cluster variance fallback."""
    names = feature_names or FEATURE_COLS
    if len(names) != X.shape[1]:
        names = [f"feature_{i}" for i in range(X.shape[1])]

    def _frame(imp: np.ndarray) -> pd.DataFrame:
        imp = np.asarray(imp).flatten()
        n = min(len(names), len(imp))
        return (
            pd.DataFrame({"feature": names[:n], "mean_abs_shap": imp[:n]})
            .sort_values("mean_abs_shap", ascending=False)
        )

    try:
        import shap
        from sklearn.ensemble import RandomForestClassifier

        rf = RandomForestClassifier(
            n_estimators=100, max_depth=8, random_state=RANDOM_STATE, n_jobs=-1
        )
        rf.fit(X, labels)
        explainer = shap.TreeExplainer(rf)
        sv = explainer.shap_values(X[: min(2000, len(X))])
        if isinstance(sv, list):
            imp = np.abs(np.array(sv)).mean(axis=(0, 1))
        else:
            imp = np.abs(sv).mean(axis=0)
        return _frame(imp)
    except Exception:
        global_mean = X.mean(axis=0)
        scores = []
        for c in np.unique(labels):
            if c < 0:
                continue
            mask = labels == c
            scores.append(np.abs(X[mask].mean(axis=0) - global_mean))
        if not scores:
            return None
        return _frame(np.mean(scores, axis=0))
