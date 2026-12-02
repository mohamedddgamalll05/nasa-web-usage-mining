"""Data loading, caching, and performance utilities."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import (
    ASSOCIATION_RULES_PATH,
    CLUSTER_LABELS_PATH,
    EXECUTIVE_KPIS_PATH,
    MODEL_COMPARISON_PATH,
    PARSED_LOG_PATH,
    PERSONAS_PATH,
    REPORTS_DIR,
    SESSIONS_PATH,
    SESSION_FEATURES_PATH,
    USER_FEATURES_PATH,
)
from src.recommendation import SmartRecommendationEngine

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PERF_SAMPLES = {
    "Fast Preview": 50_000,
    "Balanced": 150_000,
    "Full Analysis": None,
}

PERF_SESSION_CAP = {
    "Fast Preview": 8_000,
    "Balanced": 25_000,
    "Full Analysis": None,
}

PERF_FEATURE_CAP = {
    "Fast Preview": 5_000,
    "Balanced": 15_000,
    "Full Analysis": None,
}


def default_prefs(perf_mode: str) -> dict:
    fast = perf_mode == "Fast Preview"
    return {
        "top_urls": 10 if fast else 15,
        "top_rules": 15 if fast else 20,
        "top_paths": 10 if fast else 15,
        "top_users": 10 if fast else 15,
        "max_sankey": 0 if fast else (12 if perf_mode == "Balanced" else 15),
        "allow_embed": perf_mode == "Full Analysis",
        "scatter_cap": 2_000 if fast else 5_000,
    }


@st.cache_data(show_spinner=False, ttl=3600)
def load_metadata() -> dict:
    d: dict = {}
    for name, p in [
        ("executive_kpis", EXECUTIVE_KPIS_PATH),
        ("model_comparison", MODEL_COMPARISON_PATH),
        ("personas", PERSONAS_PATH),
        ("explainability", REPORTS_DIR / "explainability.json"),
        ("ablation", REPORTS_DIR / "ablation_study.json"),
        ("pipeline_summary", REPORTS_DIR / "pipeline_summary.json"),
        ("reproducibility", REPORTS_DIR / "reproducibility.json"),
    ]:
        if p.exists():
            d[name] = json.loads(p.read_text(encoding="utf-8"))
    return d


@st.cache_data(show_spinner=False, ttl=3600)
def load_requests(sample_n: int | None) -> pd.DataFrame | None:
    if not PARSED_LOG_PATH.exists():
        return None
    df = pd.read_parquet(PARSED_LOG_PATH)
    if sample_n and len(df) > sample_n:
        df = df.sample(sample_n, random_state=42).sort_values("timestamp")
    return df


@st.cache_data(show_spinner=False, ttl=3600)
def load_sessions(max_sessions: int | None) -> pd.DataFrame | None:
    if not SESSIONS_PATH.exists():
        return None
    use_cols = [
        "host", "session_id", "page_category", "timestamp", "request_order",
        "url", "status",
    ]
    try:
        df = pd.read_parquet(SESSIONS_PATH)
    except Exception:
        return None
    if max_sessions:
        ids = df["session_id"].unique()
        if len(ids) > max_sessions:
            keep = pd.Series(ids).sample(max_sessions, random_state=42)
            df = df[df["session_id"].isin(keep)]
    return df


@st.cache_data(show_spinner=False, ttl=3600)
def load_features(max_rows: int | None) -> pd.DataFrame | None:
    path = CLUSTER_LABELS_PATH if CLUSTER_LABELS_PATH.exists() else SESSION_FEATURES_PATH
    if not path.exists():
        return None
    df = pd.read_parquet(path)
    if max_rows and len(df) > max_rows:
        df = df.sample(max_rows, random_state=42)
    return df


@st.cache_data(show_spinner=False, ttl=3600)
def load_rules() -> pd.DataFrame | None:
    if not ASSOCIATION_RULES_PATH.exists():
        return None
    return pd.read_parquet(ASSOCIATION_RULES_PATH)


@st.cache_resource(show_spinner=False)
def get_recommender():
    summary_path = REPORTS_DIR / "pipeline_summary.json"
    paths = None
    if summary_path.exists():
        s = json.loads(summary_path.read_text(encoding="utf-8"))
        patterns = s.get("top_sequential_patterns", [])
        if patterns:
            paths = pd.DataFrame(patterns)
    return SmartRecommendationEngine.from_artifacts(paths)


@st.cache_data(show_spinner=False, ttl=3600)
def agg_daily_requests(_hash: str, df: pd.DataFrame) -> pd.DataFrame:
    del _hash
    return (
        df.groupby(df["timestamp"].dt.date)
        .size()
        .reset_index(name="requests")
        .rename(columns={"timestamp": "date"})
    )


@st.cache_data(show_spinner=False, ttl=3600)
def agg_hourly_requests(_hash: str, df: pd.DataFrame) -> pd.DataFrame:
    del _hash
    return df.groupby("hour").size().reset_index(name="count")


@st.cache_data(show_spinner=False, ttl=3600)
def agg_top_urls(_hash: str, df: pd.DataFrame, top_n: int) -> pd.DataFrame:
    del _hash
    out = df["url"].value_counts().head(top_n).reset_index()
    out.columns = ["url", "count"]
    return out


@st.cache_data(show_spinner=False, ttl=3600)
def agg_host_activity(_hash: str, df: pd.DataFrame, top_n: int) -> pd.DataFrame:
    del _hash
    return df.groupby("host").size().nlargest(top_n).reset_index(name="requests")


@st.cache_data(show_spinner=False, ttl=3600)
def agg_requests_per_user(_hash: str, df: pd.DataFrame, top_n: int) -> pd.DataFrame:
    del _hash
    return df.groupby("host").size().nlargest(top_n).reset_index(name="requests")


@st.cache_data(show_spinner=False, ttl=3600)
def agg_sessions_per_user(_hash: str, sessions: pd.DataFrame, top_n: int) -> pd.DataFrame:
    del _hash
    if "host" not in sessions.columns:
        return pd.DataFrame()
    return sessions.groupby("host")["session_id"].nunique().nlargest(top_n).reset_index(name="sessions")


@st.cache_data(show_spinner=False, ttl=3600)
def agg_category_paths(_hash: str, sessions: pd.DataFrame, top_n: int) -> pd.DataFrame:
    del _hash
    if "session_id" not in sessions.columns or "page_category" not in sessions.columns:
        return pd.DataFrame()
    paths = sessions.groupby("session_id")["page_category"].apply(
        lambda s: " → ".join(s.astype(str).tolist())
    )
    top = paths.value_counts().head(top_n).reset_index()
    top.columns = ["path", "sessions"]
    return top


def _df_hash(df: pd.DataFrame) -> str:
    return f"{len(df)}:{df.index[0]}:{df.index[-1]}" if len(df) else "empty"


def pipeline_ready() -> bool:
    return PARSED_LOG_PATH.exists()


def bundle_for_page(page: str, perf_mode: str, prefs: dict) -> dict:
    sample_n = PERF_SAMPLES.get(perf_mode, PERF_SAMPLES["Balanced"])
    sess_cap = PERF_SESSION_CAP.get(perf_mode)
    feat_cap = PERF_FEATURE_CAP.get(perf_mode)

    data = load_metadata()
    data.update(prefs)
    data["_perf_mode"] = perf_mode

    needs_requests = page in {
        "Mission Overview", "Traffic Analytics", "User Behavior", "Session Analysis",
    }
    needs_sessions = page in {
        "User Behavior", "Session Analysis", "Navigation Flow",
        "Sequential Patterns", "User Segmentation", "Recommendation Engine",
    }
    needs_features = page in {"Session Analysis", "User Segmentation", "Model Evaluation"}
    needs_rules = page in {"Association Rules", "Model Evaluation", "Recommendation Engine"}

    if needs_requests:
        data["requests"] = load_requests(sample_n)
    if needs_sessions:
        data["sessions"] = load_sessions(sess_cap)
    if needs_features:
        data["features"] = load_features(feat_cap)
    if needs_rules:
        data["rules"] = load_rules()

    return data
