"""Orchestrates all BONUS 1–14 extensions."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .ablation import run_ablation_study
from .bonus_viz import save_bonus_charts
from .clustering import (
    FEATURE_COLS,
    cluster_personas,
    fit_best_kmeans,
    save_cluster_results,
    shap_cluster_summary,
)
from .config import REPORTS_DIR, SAMPLE_ROWS_PER_FILE
from .executive import build_executive_kpis, build_reproducibility_report
from .explainability import save_explainability_report
from .features_advanced import ADVANCED_FEATURE_COLS, enrich_session_features
from .log_parser import load_logs_to_dataframe
from .mining import (
    build_transition_matrix,
    frequent_paths,
    mine_association_rules,
    sessions_to_transactions,
)
from .model_comparison import (
    compare_association_algorithms,
    compare_clustering_algorithms,
    save_model_comparison,
)
from .personas import persona_summary
from .preprocessing import load_or_build_sessions, prepare_modeling_matrix
from .recommendation import SmartRecommendationEngine


def run_bonus_extensions(
    requests: pd.DataFrame | None = None,
    sessions: pd.DataFrame | None = None,
    features: pd.DataFrame | None = None,
    sample_per_file: int | None = SAMPLE_ROWS_PER_FILE,
    use_cache: bool = True,
) -> dict:
    if requests is None:
        requests = load_logs_to_dataframe(sample_per_file=sample_per_file, use_cache=use_cache)
    if sessions is None or features is None:
        sessions, features = load_or_build_sessions(requests, use_cache=use_cache)

    features_adv = enrich_session_features(sessions, features)
    feature_cols = [c for c in ADVANCED_FEATURE_COLS if c in features_adv.columns]
    X = StandardScaler().fit_transform(features_adv[feature_cols].fillna(0))

    transactions = sessions_to_transactions(sessions)
    assoc_cmp = compare_association_algorithms(transactions)
    cluster_cmp = compare_clustering_algorithms(X, n_clusters=4)
    model_comp = save_model_comparison(assoc_cmp, cluster_cmp)

    rules = mine_association_rules(transactions, use_cache=use_cache)
    P, labels = build_transition_matrix(sessions, use_cache=use_cache)
    paths = frequent_paths(sessions)

    km, k_labels, km_eval = fit_best_kmeans(X)
    features_out = save_cluster_results(features_adv, k_labels, km)
    personas_tbl = cluster_personas(features_out, k_labels)
    persona_cards = persona_summary(features_out)
    shap_df = shap_cluster_summary(
        X[: min(5000, len(X))],
        k_labels[: min(5000, len(k_labels))],
        feature_names=feature_cols,
    )

    ablation = run_ablation_study(requests, features_adv)
    explain = save_explainability_report(personas_tbl, rules, shap_df)
    kpis = build_executive_kpis(requests, features_out, sessions, paths)
    repro = build_reproducibility_report()

    rec = SmartRecommendationEngine(P, labels, rules, paths)
    rec.save()
    rec_table = rec.examples_table()
    rec_table.to_csv(REPORTS_DIR / "recommendation_examples.csv", index=False)

    saved_charts = save_bonus_charts(
        requests, sessions, features_out, P, labels, X, k_labels, model_comp, feature_cols
    )

    bonus_summary = {
        "model_comparison": model_comp,
        "personas": persona_cards,
        "ablation": ablation,
        "explainability": explain,
        "executive_kpis": kpis,
        "reproducibility": repro,
        "charts_saved": saved_charts,
        "best_kmeans_k": int(km.n_clusters),
        "kmeans_evaluation": km_eval.to_dict(orient="records"),
    }
    (REPORTS_DIR / "bonus_summary.json").write_text(
        json.dumps(bonus_summary, indent=2, default=str)
    )
    return {
        "requests": requests,
        "sessions": sessions,
        "features": features_out,
        "rules": rules,
        "recommender": rec,
        "bonus_summary": bonus_summary,
    }
