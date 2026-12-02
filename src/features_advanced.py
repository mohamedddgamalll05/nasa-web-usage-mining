"""BONUS 2 — Advanced user and session behavioral features."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ADVANCED_FEATURES_PATH, USER_FEATURES_PATH

FEATURE_DOCS = {
    "n_requests": ("Total HTTP hits in session", "Volume proxy for engagement"),
    "n_unique_urls": ("Distinct URLs requested", "Content breadth"),
    "duration_sec": ("Session wall-clock length", "Stickiness / reading time"),
    "requests_per_min": ("Request intensity", "Burst traffic vs. slow browsing"),
    "bounce": ("Single-request session flag", "Landing-page effectiveness"),
    "depth": ("Unique pages per session", "Navigation depth"),
    "revisit_ratio": ("Repeat views within session", "Re-exploration behavior"),
    "avg_inter_request_sec": ("Mean gap between consecutive hits", "Reading/thinking pace"),
    "navigation_complexity": ("Category entropy × depth", "Path sophistication"),
    "exploration_score": ("Unique categories / requests", "Discovery vs. focus"),
    "returning_visitor": ("Host has >1 session in dataset", "Loyalty indicator"),
    "peak_activity_hour": ("Modal session start hour", "Scheduling / campaigns"),
}


def _session_inter_request_stats(sessions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sid, g in sessions.groupby("session_id"):
        ts = g.sort_values("request_order")["timestamp"]
        if len(ts) < 2:
            avg_gap = 0.0
        else:
            gaps = ts.diff().dt.total_seconds().dropna()
            avg_gap = float(gaps.mean()) if len(gaps) else 0.0
        cats = g["page_category"].value_counts(normalize=True)
        ent = -(cats * np.log(cats + 1e-12)).sum()
        complexity = float(ent * np.log1p(len(g)))
        rows.append(
            {
                "session_id": sid,
                "avg_inter_request_sec": avg_gap,
                "navigation_complexity": complexity,
            }
        )
    return pd.DataFrame(rows)


def build_user_features(sessions: pd.DataFrame, session_features: pd.DataFrame) -> pd.DataFrame:
    """Host-level aggregates for persona and executive KPIs."""
    host_sessions = session_features.groupby("host").agg(
        total_requests=("n_requests", "sum"),
        unique_pages=("n_unique_urls", "sum"),
        n_sessions=("session_id", "count"),
        avg_session_duration=("duration_sec", "mean"),
        avg_requests_per_min=("requests_per_min", "mean"),
        bounce_rate=("bounce", "mean"),
        avg_navigation_depth=("depth", "mean"),
        peak_activity_hour=("hour", lambda x: int(x.mode().iloc[0]) if len(x) else 0),
    )
    host_sessions["returning_visitor"] = (host_sessions["n_sessions"] > 1).astype(int)
    host_sessions["exploration_score"] = (
        session_features.groupby("host")["n_unique_categories"].mean()
        / session_features.groupby("host")["n_requests"].mean().clip(lower=1)
    )
    host_sessions = host_sessions.reset_index()
    host_sessions.to_parquet(USER_FEATURES_PATH, index=False)
    return host_sessions


def enrich_session_features(
    sessions: pd.DataFrame, session_features: pd.DataFrame
) -> pd.DataFrame:
    """Merge advanced session metrics onto base feature table."""
    if "navigation_complexity" in session_features.columns:
        return session_features
    extra = _session_inter_request_stats(sessions)
    out = session_features.merge(extra.reset_index(), on="session_id", how="left")
    out["exploration_score"] = (
        out["n_unique_categories"] / out["n_requests"].clip(lower=1)
    ).clip(0, 1)
    out["avg_inter_request_sec"] = out["avg_inter_request_sec"].fillna(0)
    out["navigation_complexity"] = out["navigation_complexity"].fillna(0)

    user = build_user_features(sessions, out)
    out = out.merge(
        user[["host", "returning_visitor", "peak_activity_hour"]],
        on="host",
        how="left",
        suffixes=("", "_user"),
    )
    if "peak_activity_hour_user" in out.columns:
        out["peak_activity_hour"] = out["peak_activity_hour_user"].fillna(
            out.get("hour", 0)
        )
        out.drop(columns=["peak_activity_hour_user"], inplace=True)

    out.to_parquet(ADVANCED_FEATURES_PATH, index=False)
    return out


ADVANCED_FEATURE_COLS = [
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
    "avg_inter_request_sec",
    "navigation_complexity",
    "exploration_score",
    "bounce",
    "returning_visitor",
]
