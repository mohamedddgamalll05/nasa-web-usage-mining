"""BONUS 4 — Behavioral persona discovery and business playbooks."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .config import PERSONAS_PATH, REPORTS_DIR


PERSONA_DEFINITIONS = [
    {
        "id": "bounce",
        "name": "Bounce Visitors",
        "rule": lambda r: r["bounce"] >= 0.5 or r["n_requests"] <= 1,
        "characteristics": "Single-page or single-request sessions",
        "behavior": "Land and leave without exploration",
        "business_value": "Identify weak landing pages and ad targeting mismatch",
        "actions": "Improve entry content, reduce load time, A/B test headlines",
    },
    {
        "id": "casual",
        "name": "Casual Visitors",
        "rule": lambda r: r["n_requests"] <= 3 and r["duration_sec"] < 120,
        "characteristics": "Short, shallow visits",
        "behavior": "Quick scans of home or one topic",
        "business_value": "Top-of-funnel awareness; retargeting pool",
        "actions": "Surface popular links, newsletter signup, related missions",
    },
    {
        "id": "explorer",
        "name": "Explorers",
        "rule": lambda r: r["n_unique_categories"] >= 3 and r["n_requests"] >= 5,
        "characteristics": "Multi-section browsing",
        "behavior": "Cross-topic navigation (shuttle + history + facts)",
        "business_value": "High interest; cross-sell educational bundles",
        "actions": "Recommend curated trails, mission timelines, multimedia",
    },
    {
        "id": "power",
        "name": "Power Users",
        "rule": lambda r: r["n_requests"] >= 15 or r["duration_sec"] >= 600,
        "characteristics": "Deep sessions, many requests",
        "behavior": "Sustained research-style usage",
        "business_value": "Core audience for premium content and partnerships",
        "actions": "Offer download packs, API feeds, advanced search",
    },
    {
        "id": "returning",
        "name": "Returning Users",
        "rule": lambda r: r.get("returning_visitor", 0) >= 1,
        "characteristics": "Multiple sessions from same host",
        "behavior": "Repeat access over July–August window",
        "business_value": "Loyalty metric; lower acquisition cost",
        "actions": "Personalize homepage, show 'continue where you left off'",
    },
    {
        "id": "high_engagement",
        "name": "High-Engagement Users",
        "rule": lambda r: r["exploration_score"] >= 0.5 and r["pct_success"] >= 0.85,
        "characteristics": "Diverse categories with successful responses",
        "behavior": "Efficient, successful multi-area browsing",
        "business_value": "Template for ideal user journeys",
        "actions": "Clone navigation patterns in site redesign",
    },
]


def assign_personas(features: pd.DataFrame) -> pd.DataFrame:
    out = features.copy()
    out["persona"] = "Standard Navigator"
    for p in reversed(PERSONA_DEFINITIONS):
        mask = out.apply(p["rule"], axis=1)
        out.loc[mask, "persona"] = p["name"]
        out.loc[mask, "persona_id"] = p["id"]
    return out


def persona_summary(features: pd.DataFrame) -> list[dict]:
    assigned = assign_personas(features)
    cards = []
    for p in PERSONA_DEFINITIONS:
        sub = assigned[assigned["persona"] == p["name"]]
        if sub.empty:
            continue
        cards.append(
            {
                **{k: p[k] for k in ("name", "characteristics", "behavior", "business_value", "actions")},
                "sessions": int(len(sub)),
                "share": round(len(sub) / len(assigned), 4),
                "avg_requests": round(sub["n_requests"].mean(), 2),
                "avg_duration_sec": round(sub["duration_sec"].mean(), 2),
                "avg_depth": round(sub["depth"].mean(), 2),
            }
        )
    PERSONAS_PATH.write_text(json.dumps(cards, indent=2))
    return cards
