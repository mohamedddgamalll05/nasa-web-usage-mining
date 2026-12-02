"""BONUS 7 — Model explainability narratives."""
from __future__ import annotations

import json

import pandas as pd

from .config import REPORTS_DIR


def explain_clusters(personas_df: pd.DataFrame, shap_df: pd.DataFrame | None) -> list[dict]:
    insights = []
    for _, row in personas_df.iterrows():
        insights.append(
            {
                "cluster": int(row["cluster"]),
                "persona": row.get("persona", "Unknown"),
                "why": (
                    f"Cluster {int(row['cluster'])} forms around "
                    f"avg {row['n_requests']:.1f} requests, "
                    f"{row['duration_sec']:.0f}s duration, bounce rate {row.get('bounce', 0):.2f}."
                ),
                "business_action": _cluster_action(row),
            }
        )
    if shap_df is not None and not shap_df.empty:
        top = shap_df.iloc[0]["feature"]
        insights.append(
            {
                "global_driver": top,
                "why": f"SHAP identifies '{top}' as the strongest separator across segments.",
                "business_action": "Weight this metric in campaign scoring models.",
            }
        )
    return insights


def _cluster_action(row: pd.Series) -> str:
    p = str(row.get("persona", ""))
    if "Bounce" in p:
        return "Revise landing pages; reduce asset weight on entry URLs."
    if "explorer" in p.lower() or "Deep" in p:
        return "Promote cross-linked mission hubs and related media."
    if "Media" in p:
        return "Optimize CDN for images; lazy-load non-critical GIFs."
    return "Maintain current IA; monitor with weekly funnel reports."


def explain_rules(rules: pd.DataFrame, top_n: int = 5) -> list[dict]:
    out = []
    for _, r in rules.head(top_n).iterrows():
        ant = r["antecedents"]
        cons = r["consequents"]
        if isinstance(ant, str):
            ant_s = ant
        else:
            ant_s = ",".join(sorted(ant))
        if isinstance(cons, str):
            cons_s = cons
        else:
            cons_s = ",".join(sorted(cons))
        out.append(
            {
                "rule": f"{ant_s} → {cons_s}",
                "lift": round(float(r["lift"]), 3),
                "why_important": f"Lift {r['lift']:.2f} shows co-access stronger than independence.",
                "business_action": f"When users view {ant_s}, surface {cons_s} prominently.",
            }
        )
    return out


def save_explainability_report(
    personas_df: pd.DataFrame,
    rules: pd.DataFrame,
    shap_df: pd.DataFrame | None,
) -> dict:
    payload = {
        "clusters": explain_clusters(personas_df, shap_df),
        "rules": explain_rules(rules),
        "markov_note": (
            "Markov transitions capture sequential order; association rules capture "
            "co-occurrence in a session. Combining both improves next-page ranking."
        ),
    }
    (REPORTS_DIR / "explainability.json").write_text(json.dumps(payload, indent=2))
    return payload
