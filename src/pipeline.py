"""End-to-end CRISP-DM pipeline orchestration."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .clustering import (
    FEATURE_COLS,
    add_tsne,
    cluster_personas,
    evaluate_kmeans,
    fit_best_kmeans,
    fit_dbscan,
    fit_hierarchical,
    save_cluster_results,
    shap_cluster_summary,
    _clustering_features,
)
from .config import REPORTS_DIR, SAMPLE_ROWS_PER_FILE
from .log_parser import load_logs_to_dataframe
from .mining import (
    build_transition_matrix,
    frequent_paths,
    mine_association_rules,
    sessions_to_transactions,
    traffic_statistics,
    top_pages,
)
from .preprocessing import load_or_build_sessions, prepare_modeling_matrix
from .bonus_pipeline import run_bonus_extensions
from .recommendation import SmartRecommendationEngine
from .visualization import (
    cluster_scatter,
    hourly_traffic,
    rules_network,
    sankey_navigation,
    save_all_charts,
    session_duration_violin,
    status_distribution,
    top_urls_chart,
    transition_heatmap,
    tsne_plot,
)


def run_full_pipeline(
    sample_per_file: int | None = SAMPLE_ROWS_PER_FILE,
    use_cache: bool = True,
) -> dict:
    """Execute all phases and persist artifacts for notebook & Streamlit."""
    requests = load_logs_to_dataframe(sample_per_file=sample_per_file, use_cache=use_cache)
    sessions, features = load_or_build_sessions(requests, use_cache=use_cache)
    features, scaler, pca, X = prepare_modeling_matrix(features)

    stats = traffic_statistics(requests)
    transactions = sessions_to_transactions(sessions)
    rules = mine_association_rules(transactions, use_cache=use_cache)
    P, labels = build_transition_matrix(sessions, use_cache=use_cache)
    paths = frequent_paths(sessions)

    km, k_labels, km_eval = fit_best_kmeans(X)
    features_clustered = save_cluster_results(features, k_labels, km)
    personas = cluster_personas(features_clustered, k_labels)
    _, db_labels = fit_dbscan(X)
    _, hc_labels = fit_hierarchical(X, n_clusters=int(km.n_clusters))
    shap_df = shap_cluster_summary(
        X[: min(5000, len(X))],
        k_labels[: min(5000, len(k_labels))],
        feature_names=FEATURE_COLS,
    )
    tsne_df = add_tsne(features_clustered, X)

    rec = SmartRecommendationEngine(P, labels, rules, paths)
    rec.save()

    # BONUS 1–14 extensions
    bonus = run_bonus_extensions(
        requests=requests,
        sessions=sessions,
        features=features_clustered,
        use_cache=use_cache,
    )

    # Charts
    save_all_charts(hourly_traffic(requests), "hourly_traffic")
    save_all_charts(status_distribution(requests), "status_distribution")
    save_all_charts(top_urls_chart(top_pages(sessions)), "top_urls")
    save_all_charts(session_duration_violin(features), "session_duration")
    save_all_charts(cluster_scatter(features_clustered), "cluster_pca")
    save_all_charts(tsne_plot(tsne_df), "cluster_tsne")
    save_all_charts(transition_heatmap(P, labels), "transition_matrix")
    save_all_charts(rules_network(rules), "association_network")
    try:
        save_all_charts(sankey_navigation(sessions), "navigation_sankey")
    except Exception:
        pass  # optional: large logs may timeout; notebook can rebuild

    summary = {
        "traffic_statistics": stats,
        "n_sessions": int(features.shape[0]),
        "n_association_rules": int(len(rules)),
        "best_kmeans_k": int(km.n_clusters),
        "kmeans_evaluation": km_eval.to_dict(orient="records"),
        "top_sequential_patterns": paths.head(10).to_dict(orient="records"),
        "cluster_personas": personas.to_dict(orient="records"),
        "bonus": bonus.get("bonus_summary", {}),
    }
    (REPORTS_DIR / "pipeline_summary.json").write_text(
        json.dumps(summary, indent=2, default=str)
    )
    if shap_df is not None:
        shap_df.to_csv(REPORTS_DIR / "shap_importance.csv", index=False)

    return {
        "requests": requests,
        "sessions": sessions,
        "features": features_clustered,
        "rules": rules,
        "transition_matrix": P,
        "transition_labels": labels,
        "personas": personas,
        "summary": summary,
        "recommender": rec,
    }
