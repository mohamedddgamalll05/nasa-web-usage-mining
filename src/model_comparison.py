"""BONUS 1 — Algorithm comparison: runtime, quality, interpretability."""
from __future__ import annotations

import json
import time
from typing import Any

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score

from .config import MIN_CONFIDENCE, MIN_SUPPORT, MODEL_COMPARISON_PATH, RANDOM_STATE, REPORTS_DIR


def compare_association_algorithms(
    transactions: list[list[str]],
    min_support: float = MIN_SUPPORT,
) -> pd.DataFrame:
    te = TransactionEncoder()
    enc = pd.DataFrame(
        te.fit(transactions).transform(transactions), columns=te.columns_
    )
    rows = []
    for name, fn in [("Apriori", apriori), ("FP-Growth", fpgrowth)]:
        t0 = time.perf_counter()
        itemsets = fn(enc, min_support=min_support, use_colnames=True)
        elapsed = time.perf_counter() - t0
        n_rules = 0
        if len(itemsets):
            rules = association_rules(
                itemsets, metric="confidence", min_threshold=MIN_CONFIDENCE
            )
            n_rules = len(rules)
        rows.append(
            {
                "algorithm": name,
                "task": "Association Rules",
                "runtime_sec": round(elapsed, 4),
                "itemsets": len(itemsets),
                "rules": n_rules,
                "scalability": "High" if name == "FP-Growth" else "Medium",
                "interpretability": "High",
            }
        )
    return pd.DataFrame(rows)


def compare_clustering_algorithms(X: np.ndarray, n_clusters: int = 4) -> pd.DataFrame:
    rows = []
    configs: list[tuple[str, Any, np.ndarray]] = []

    t0 = time.perf_counter()
    km = KMeans(n_clusters=n_clusters, random_state=RANDOM_STATE, n_init=10)
    km_labels = km.fit_predict(X)
    configs.append(("K-Means", time.perf_counter() - t0, km_labels))

    t0 = time.perf_counter()
    db = DBSCAN(eps=0.8, min_samples=15)
    db_labels = db.fit_predict(X)
    configs.append(("DBSCAN", time.perf_counter() - t0, db_labels))

    t0 = time.perf_counter()
    hc = AgglomerativeClustering(n_clusters=n_clusters)
    hc_labels = hc.fit_predict(X)
    configs.append(("Hierarchical", time.perf_counter() - t0, hc_labels))

    for name, elapsed, labels in configs:
        n_noise = int((labels == -1).sum()) if name == "DBSCAN" else 0
        valid = labels[labels >= 0]
        Xv = X[labels >= 0] if name == "DBSCAN" else X
        sil = (
            silhouette_score(Xv, valid)
            if len(np.unique(valid)) > 1 and len(valid) > n_clusters
            else float("nan")
        )
        dbi = (
            davies_bouldin_score(Xv, valid)
            if len(np.unique(valid)) > 1
            else float("nan")
        )
        rows.append(
            {
                "algorithm": name,
                "task": "Clustering",
                "runtime_sec": round(elapsed, 4),
                "n_clusters": len(np.unique(valid)),
                "noise_points": n_noise,
                "silhouette": round(float(sil), 4) if sil == sil else None,
                "davies_bouldin": round(float(dbi), 4) if dbi == dbi else None,
                "scalability": (
                    "High" if name == "K-Means" else "Medium" if name == "DBSCAN" else "Low"
                ),
                "interpretability": (
                    "High" if name == "Hierarchical" else "Medium"
                ),
                "business_usefulness": (
                    "Segmentation & campaigns"
                    if name == "K-Means"
                    else "Anomaly / bot detection"
                    if name == "DBSCAN"
                    else "Org charts / taxonomy"
                ),
            }
        )
    return pd.DataFrame(rows)


def save_model_comparison(
    assoc_df: pd.DataFrame, cluster_df: pd.DataFrame
) -> dict:
    payload = {
        "association": assoc_df.to_dict(orient="records"),
        "clustering": cluster_df.to_dict(orient="records"),
    }
    MODEL_COMPARISON_PATH.write_text(json.dumps(payload, indent=2))
    return payload
