"""Sessionization, cleaning, and feature engineering pipelines."""
from __future__ import annotations

import json
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from .config import (
    BOT_MIN_SESSION_REQUESTS,
    SESSION_FEATURES_PATH,
    SESSION_TIMEOUT_MINUTES,
    SESSIONS_PATH,
)
from .log_parser import flag_bots


def clean_requests(df: pd.DataFrame, remove_bots: bool = True) -> pd.DataFrame:
    """Apply paper-aligned cleaning: valid status, dedupe, optional bot removal."""
    out = df.copy()
    out = out[out["status"].notna()]
    out = out[(out["status"] >= 100) & (out["status"] < 600)]
    out["is_bot"] = flag_bots(out)
    if remove_bots:
        out = out[~out["is_bot"]]
    out = out.drop_duplicates(
        subset=["host", "timestamp", "method", "url", "status"],
        keep="first",
    )
    return out.reset_index(drop=True)


def _page_category(url: str) -> str:
    """Coarse content category for NASA site structure."""
    u = url.lower()
    if "/shuttle/" in u:
        return "shuttle"
    if "/history/" in u:
        return "history"
    if "/images/" in u or u.endswith((".gif", ".jpg", ".jpeg", ".png")):
        return "media"
    if u.rstrip("/") in ("", "/"):
        return "home"
    if "/facts/" in u:
        return "facts"
    return "other"


def sessionize(
    df: pd.DataFrame,
    timeout_minutes: int = SESSION_TIMEOUT_MINUTES,
    page_views_only: bool = False,
) -> pd.DataFrame:
    """
    Divide clickstreams into server sessions using 30-minute inactivity timeout
    (Cooley, Srivastava et al., 2000).
    """
    data = df.sort_values(["host", "timestamp"]).copy()
    if page_views_only:
        data = data[~data["is_image"]]

    data["page_category"] = data["url"].apply(_page_category)
    gap = data.groupby("host")["timestamp"].diff()
    new_session = gap.isna() | (gap > pd.Timedelta(minutes=timeout_minutes))
    data["session_idx"] = new_session.groupby(data["host"]).cumsum().astype(int)
    data["session_id"] = (
        data["host"].astype(str)
        + "_"
        + data["session_idx"].astype(str)
        + "_"
        + data["source_file"].str.replace("NASA_access_log_", "", regex=False)
    )
    data["request_order"] = data.groupby("session_id").cumcount() + 1
    return data


def build_session_features(sessions_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate behavioral features per server session."""
    g = sessions_df.groupby("session_id")
    agg = g.agg(
        host=("host", "first"),
        n_requests=("url", "count"),
        n_unique_urls=("url", "nunique"),
        n_unique_categories=("page_category", "nunique"),
        session_start=("timestamp", "min"),
        session_end=("timestamp", "max"),
        total_bytes=("bytes", lambda x: x.fillna(0).sum()),
        pct_images=("is_image", "mean"),
        pct_success=("status", lambda x: (x == 200).mean()),
        source_file=("source_file", "first"),
    )
    agg["duration_sec"] = (
        agg["session_end"] - agg["session_start"]
    ).dt.total_seconds().clip(lower=0)
    agg["requests_per_min"] = agg["n_requests"] / (
        (agg["duration_sec"] / 60).replace(0, np.nan)
    ).fillna(agg["n_requests"])
    agg["depth"] = agg["n_unique_urls"]
    agg["bounce"] = (agg["n_requests"] == 1).astype(int)
    agg["revisit_ratio"] = 1 - (agg["n_unique_urls"] / agg["n_requests"].clip(lower=1))
    agg["hour"] = agg["session_start"].dt.hour
    agg["dow"] = agg["session_start"].dt.dayofweek

    # Filter extreme automated sessions
    agg = agg[agg["n_requests"] < BOT_MIN_SESSION_REQUESTS]
    return agg.reset_index()


def prepare_modeling_matrix(
    session_features: pd.DataFrame,
    n_components: int = 10,
) -> tuple[pd.DataFrame, StandardScaler, PCA, np.ndarray]:
    """Scale session features and apply PCA for clustering visualization."""
    numeric_cols = [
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
    X = session_features[numeric_cols].fillna(0)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    pca = PCA(n_components=min(n_components, X_scaled.shape[1]), random_state=42)
    X_pca = pca.fit_transform(X_scaled)
    session_features = session_features.copy()
    for i in range(X_pca.shape[1]):
        session_features[f"pca_{i+1}"] = X_pca[:, i]
    return session_features, scaler, pca, X_scaled


def save_artifacts(sessions: pd.DataFrame, features: pd.DataFrame) -> None:
    sessions.to_parquet(SESSIONS_PATH, index=False)
    features.to_parquet(SESSION_FEATURES_PATH, index=False)


def load_or_build_sessions(
    requests: pd.DataFrame,
    use_cache: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if use_cache and SESSIONS_PATH.exists() and SESSION_FEATURES_PATH.exists():
        return pd.read_parquet(SESSIONS_PATH), pd.read_parquet(SESSION_FEATURES_PATH)

    cleaned = clean_requests(requests)
    sessions = sessionize(cleaned)
    features = build_session_features(sessions)
    save_artifacts(sessions, features)
    return sessions, features
