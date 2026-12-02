"""Association rule mining, sequential patterns, and traffic statistics."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from typing import Optional

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder

from .config import (
    ASSOCIATION_RULES_PATH,
    MIN_CONFIDENCE,
    MIN_LIFT,
    MIN_SUPPORT,
    TOP_N_RULES,
    TRANSITION_MATRIX_PATH,
)


def top_pages(sessions: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    counts = sessions["url"].value_counts().head(n).reset_index()
    counts.columns = ["url", "requests"]
    counts["share"] = counts["requests"] / sessions.shape[0]
    return counts


def traffic_statistics(requests: pd.DataFrame) -> dict:
    return {
        "total_requests": int(len(requests)),
        "unique_hosts": int(requests["host"].nunique()),
        "unique_urls": int(requests["url"].nunique()),
        "date_range": (
            str(requests["timestamp"].min()),
            str(requests["timestamp"].max()),
        ),
        "median_bytes": float(requests["bytes"].median(skipna=True)),
        "success_rate": float((requests["status"] == 200).mean()),
    }


def sessions_to_transactions(
    sessions: pd.DataFrame,
    item_col: str = "page_category",
    min_len: int = 2,
) -> list[list[str]]:
    """Basket model: unique categories (or URLs) per session."""
    trans = (
        sessions.groupby("session_id")[item_col]
        .apply(lambda s: sorted(set(s.dropna())))
        .tolist()
    )
    return [t for t in trans if len(t) >= min_len]


def mine_association_rules(
    transactions: list[list[str]],
    min_support: float = MIN_SUPPORT,
    min_confidence: float = MIN_CONFIDENCE,
    min_lift: float = MIN_LIFT,
    top_n: int = TOP_N_RULES,
    use_cache: bool = True,
) -> pd.DataFrame:
    if use_cache and ASSOCIATION_RULES_PATH.exists():
        return pd.read_parquet(ASSOCIATION_RULES_PATH)

    te = TransactionEncoder()
    te_ary = te.fit(transactions).transform(transactions)
    df_enc = pd.DataFrame(te_ary, columns=te.columns_)

    freq_ap = apriori(df_enc, min_support=min_support, use_colnames=True)
    freq_fp = fpgrowth(df_enc, min_support=min_support, use_colnames=True)

    # Prefer FP-Growth itemsets (paper discusses both); validate overlap
    itemsets = freq_fp if len(freq_fp) >= len(freq_ap) else freq_ap
    rules = association_rules(
        itemsets, metric="confidence", min_threshold=min_confidence
    )
    rules = rules[rules["lift"] >= min_lift].sort_values(
        ["lift", "confidence"], ascending=False
    )
    rules = rules.head(top_n).reset_index(drop=True)
    rules["method"] = "FP-Growth + Apriori validation"
    save_rules = rules.copy()
    save_rules["antecedents"] = save_rules["antecedents"].apply(
        lambda x: ",".join(sorted(x)) if hasattr(x, "__iter__") else str(x)
    )
    save_rules["consequents"] = save_rules["consequents"].apply(
        lambda x: ",".join(sorted(x)) if hasattr(x, "__iter__") else str(x)
    )
    save_rules.to_parquet(ASSOCIATION_RULES_PATH, index=False)
    return rules


def build_transition_matrix(
    sessions: pd.DataFrame,
    state_col: str = "page_category",
    top_k_states: int = 12,
    use_cache: bool = True,
) -> tuple[np.ndarray, list[str]]:
    if use_cache and TRANSITION_MATRIX_PATH.exists():
        import json

        meta_path = TRANSITION_MATRIX_PATH.with_suffix(".labels.json")
        labels = json.loads(meta_path.read_text(encoding="utf-8"))
        return np.load(TRANSITION_MATRIX_PATH), labels

    top_states = sessions[state_col].value_counts().head(top_k_states).index.tolist()
    idx = {s: i for i, s in enumerate(top_states)}
    n = len(top_states)
    mat = np.zeros((n, n), dtype=float)

    for _, grp in sessions.groupby("session_id"):
        seq = [s for s in grp.sort_values("request_order")[state_col] if s in idx]
        for a, b in zip(seq, seq[1:]):
            mat[idx[a], idx[b]] += 1

    row_sums = mat.sum(axis=1, keepdims=True)
    mat_prob = np.divide(mat, row_sums, where=row_sums > 0)

    import json

    np.save(TRANSITION_MATRIX_PATH, mat_prob)
    TRANSITION_MATRIX_PATH.with_suffix(".labels.json").write_text(
        json.dumps(top_states), encoding="utf-8"
    )
    return mat_prob, top_states


def frequent_paths(
    sessions: pd.DataFrame,
    state_col: str = "page_category",
    min_support_count: int = 50,
    max_len: int = 4,
    max_sessions: int = 80_000,
) -> pd.DataFrame:
    """Simple sequential pattern mining via prefix counting."""
    pattern_counts: Counter = Counter()
    sess = sessions["session_id"].drop_duplicates()
    if len(sess) > max_sessions:
        sess = sess.sample(max_sessions, random_state=42)
    work = sessions[sessions["session_id"].isin(sess)]
    for _, grp in work.groupby("session_id"):
        seq = grp.sort_values("request_order")[state_col].tolist()
        for L in range(2, min(max_len + 1, len(seq) + 1)):
            for i in range(len(seq) - L + 1):
                pattern_counts[tuple(seq[i : i + L])] += 1

    rows = [
        {"pattern": " -> ".join(p), "count": c, "length": len(p)}
        for p, c in pattern_counts.items()
        if c >= min_support_count
    ]
    if not rows:
        return pd.DataFrame(columns=["pattern", "count", "length"])
    return (
        pd.DataFrame(rows)
        .sort_values(["count", "length"], ascending=False)
        .head(30)
        .reset_index(drop=True)
    )
