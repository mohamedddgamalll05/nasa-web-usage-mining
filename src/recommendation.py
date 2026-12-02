"""BONUS 5/6 — Markov + association + sequential hybrid recommender."""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
import pandas as pd

from .config import ASSOCIATION_RULES_PATH, RECOMMENDATIONS_PATH, TRANSITION_MATRIX_PATH


class SmartRecommendationEngine:
    """
    Intelligent next-page recommendations combining:
    - Markov transition probabilities (sequential order)
    - Association rules (co-occurrence in session)
    - Sequential patterns (frequent paths)
    """

    def __init__(
        self,
        transition_matrix: np.ndarray,
        state_labels: list[str],
        rules: pd.DataFrame | None = None,
        sequential_patterns: pd.DataFrame | None = None,
    ):
        self.P = transition_matrix
        self.states = state_labels
        self.rules = rules
        self.sequential_patterns = sequential_patterns
        self._rule_map = self._build_rule_map(rules) if rules is not None else {}
        self._seq_map = self._build_seq_map(sequential_patterns)

    @classmethod
    def from_artifacts(cls, paths_df: pd.DataFrame | None = None) -> "SmartRecommendationEngine":
        labels = json.loads(
            TRANSITION_MATRIX_PATH.with_suffix(".labels.json").read_text(encoding="utf-8")
        )
        P = np.load(TRANSITION_MATRIX_PATH)
        rules = None
        if ASSOCIATION_RULES_PATH.exists():
            rules = pd.read_parquet(ASSOCIATION_RULES_PATH)
        return cls(P, labels, rules, paths_df)

    @staticmethod
    def _to_set(val) -> set:
        if isinstance(val, (set, frozenset)):
            return set(val)
        if isinstance(val, str):
            return {v.strip() for v in val.split(",") if v.strip()}
        return {str(val)}

    def _build_rule_map(self, rules: pd.DataFrame) -> dict[str, list[tuple[str, float]]]:
        mapping: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for _, r in rules.iterrows():
            lift = float(r.get("lift", 1.0))
            for a in self._to_set(r["antecedents"]):
                for c in self._to_set(r["consequents"]):
                    if c != a:
                        mapping[str(a)].append((str(c), lift))
        return dict(mapping)

    def _build_seq_map(self, paths: pd.DataFrame | None) -> dict[str, list[tuple[str, float]]]:
        mapping: dict[str, list[tuple[str, float]]] = defaultdict(list)
        if paths is None or paths.empty:
            return mapping
        for _, row in paths.head(20).iterrows():
            parts = str(row["pattern"]).split(" -> ")
            if len(parts) >= 2:
                mapping[parts[0]].append((parts[1], float(row["count"])))
        return dict(mapping)

    def recommend(self, current: str, top_k: int = 5) -> list[dict]:
        scores: dict[str, dict] = {}

        def _add(item: str, score: float, source: str):
            if item == current:
                return
            if item not in scores or score > scores[item]["score"]:
                scores[item] = {"item": item, "score": score, "source": source}
            elif item in scores:
                scores[item]["score"] = min(1.0, scores[item]["score"] + score * 0.2)
                scores[item]["source"] += f"+{source}"

        if current in self.states:
            i = self.states.index(current)
            for j, p in enumerate(self.P[i]):
                if p > 0:
                    _add(self.states[j], float(p) * 0.5, "markov")

        for item, lift in self._rule_map.get(current, []):
            _add(item, min(0.45, 0.15 * lift), "association")

        max_c = 1.0
        for item, cnt in self._seq_map.get(current, []):
            max_c = max(max_c, cnt)
        for item, cnt in self._seq_map.get(current, []):
            _add(item, 0.35 * (cnt / max_c), "sequential")

        ranked = sorted(scores.values(), key=lambda x: -x["score"])
        return ranked[:top_k]

    def examples_table(self) -> pd.DataFrame:
        rows = []
        for state in self.states[:8]:
            for rec in self.recommend(state, top_k=3):
                rows.append({"current_page": state, **rec})
        return pd.DataFrame(rows)

    def save(self) -> None:
        RECOMMENDATIONS_PATH.write_text(
            json.dumps(
                {
                    "states": self.states,
                    "matrix_shape": list(self.P.shape),
                    "engine": "SmartRecommendationEngine",
                },
                indent=2,
            )
        )


# Backward compatibility
NavigationRecommender = SmartRecommendationEngine
