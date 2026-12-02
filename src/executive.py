"""BONUS 9 — Executive KPIs and reproducibility documentation."""
from __future__ import annotations

import json

import pandas as pd

from .config import EXECUTIVE_KPIS_PATH, REPRODUCIBILITY_PATH, REPORTS_DIR


def build_executive_kpis(
    requests: pd.DataFrame,
    features: pd.DataFrame,
    sessions: pd.DataFrame,
    paths_df: pd.DataFrame,
) -> dict:
    peak_hour = int(requests.groupby("hour").size().idxmax())
    tp = sessions["url"].value_counts().head(5).reset_index()
    tp.columns = ["url", "requests"]
    top_pages = tp.to_dict(orient="records")
    kpis = {
        "total_users": int(requests["host"].nunique()),
        "total_sessions": int(features["session_id"].nunique()),
        "total_requests": int(len(requests)),
        "avg_session_duration_sec": round(float(features["duration_sec"].mean()), 2),
        "bounce_rate": round(float(features["bounce"].mean()), 4),
        "peak_traffic_hour": peak_hour,
        "top_pages": top_pages,
        "most_common_paths": paths_df.head(5).to_dict(orient="records")
        if paths_df is not None and len(paths_df)
        else [],
    }
    EXECUTIVE_KPIS_PATH.write_text(json.dumps(kpis, indent=2, default=str))
    return kpis


def build_reproducibility_report() -> dict:
    report = {
        "paper_setup": {
            "dataset": "Survey uses multiple sources; exemplar server logs",
            "preprocessing": "30-min session timeout; user ID via IP/cookies/heuristics",
            "features": "Page views, clickstreams, episodes",
            "algorithms": "Association, classification, clustering (survey)",
            "evaluation": "Qualitative taxonomy + WebSIFT prototype",
        },
        "my_setup": {
            "dataset": "NASA Jul+Aug 1995 HTTP logs (full combined)",
            "preprocessing": "Combined log parser, bot filter, 30-min sessions",
            "features": "Basic + advanced behavioral engineered features",
            "algorithms": "Apriori, FP-Growth, KMeans, DBSCAN, Hierarchical, Markov, hybrid rec",
            "evaluation": "Silhouette, Davies-Bouldin, support/confidence/lift, ablation",
        },
        "reproducible": [
            "Session timeout methodology",
            "Three-phase mining pipeline (preprocess → discover → analyze)",
            "Association rule framework",
            "Clickstream / path analysis concept",
        ],
        "not_fully_reproducible": [
            "Exact WebSIFT system internals",
            "Client-side cache correction",
            "Cookie-based user stitching (not in NASA logs)",
            "Numeric benchmarks (paper is survey, not single dataset)",
        ],
        "why_differences": (
            "NASA logs lack session cookies; we use host proxy. Paper aggregates many "
            "commercial systems; we deliver quantitative metrics on one benchmark."
        ),
        "future_research": [
            "Deep learning clickstream models (RNN/Transformer)",
            "Graph neural networks on site topology",
            "Reinforcement learning for recommendations",
            "Real-time Kafka/Flink pipelines",
            "Cloud-native deployment (K8s, feature store)",
        ],
        "ethics_privacy": {
            "concerns": ["IP/host identification", "No explicit consent in 1995 logs", "Re-identification risk"],
            "mitigations": [
                "Hash/anonymize hosts in production",
                "Aggregate reporting only in dashboards",
                "Retention limits and GDPR lawful basis review",
                "Cookie consent for modern tracking",
                "Responsible AI: bias checks on segments",
            ],
        },
        "deployment_architecture": {
            "layers": [
                "User → Streamlit Dashboard",
                "→ Upload / API Gateway",
                "→ Preprocessing Layer (parse, sessionize, clean)",
                "→ Analytics Engine (cluster, rules, Markov)",
                "→ Recommendation Engine",
                "→ Results Store (parquet, charts, reports)",
            ]
        },
    }
    REPRODUCIBILITY_PATH.write_text(json.dumps(report, indent=2))
    (REPORTS_DIR / "ethics_privacy.md").write_text(_ethics_markdown(), encoding="utf-8")
    return report


def _ethics_markdown() -> str:
    return """# Ethical & Privacy Analysis (BONUS 12)

## Concerns
- **User privacy:** Hostnames/IPs are pseudonymous identifiers.
- **Session tracking:** Heuristic sessionization can mis-attribute users behind NAT.
- **GDPR:** Modern reuse requires lawful basis, minimization, and erasure rights.
- **Security:** Raw logs must not be exposed in public dashboards.

## Mitigation Strategies
1. Hash identifiers at ingest; never display raw IPs to analysts without role access.
2. Publish only aggregated KPIs externally.
3. Document retention (e.g., 90-day rolling window).
4. Obtain consent for client-side tracking in production systems.
5. Audit recommendation models for segment bias (geography, bot contamination).

## Responsible AI
- Explain recommendations (Markov + rules + lift).
- Allow opt-out of personalization.
- Human review for high-stakes content changes.
"""
