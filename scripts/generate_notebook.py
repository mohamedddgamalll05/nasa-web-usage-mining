#!/usr/bin/env python
"""Generate final_project.ipynb with CRISP-DM structure."""
import json
from pathlib import Path

NB_PATH = Path(__file__).resolve().parents[1] / "notebooks" / "final_project.ipynb"


def md(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "metadata": {},
        "source": source.splitlines(keepends=True),
        "outputs": [],
        "execution_count": None,
    }


cells = [
    md(
        """# Web Usage Mining and User Navigation Pattern Discovery
## NASA Web Server Logs (Jul–Aug 1995)

**Course:** Data Mining Final Project · **Framework:** CRISP-DM  
**Reference Paper:** Cooley, Srivastava, Deshpande & Tan — *Web Usage Mining: Discovery and Applications of Usage Patterns from Web Data* (SIGKDD Explorations, 2000)

---

### Executive Summary
This notebook reimplements the **three-phase Web Usage Mining pipeline** (preprocessing → pattern discovery → pattern analysis) on the classic **NASA HTTP server logs**, extending the survey methodology with modern ML, explainability, and an interactive deployment layer.

| Phase | Deliverable |
|-------|-------------|
| Business Understanding | Problem framing, stakeholders, success metrics |
| Data Understanding | Parsed logs, EDA, temporal & navigation visuals |
| Data Preparation | Cleaning, 30-min sessionization, feature engineering |
| Modeling | Association rules, clustering, sequential patterns, recommendations |
| Evaluation | Metrics vs. paper assumptions, limitations |
| Deployment | Streamlit analytics app + ethics discussion |
"""
    ),
    code(
        """# Environment setup
import sys
from pathlib import Path

PROJECT_ROOT = Path.cwd().resolve()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import plotly.io as pio

from src import config
from src.log_parser import load_logs_to_dataframe, malformed_rate, flag_bots
from src.preprocessing import clean_requests, sessionize, load_or_build_sessions, prepare_modeling_matrix
from src.mining import (
    traffic_statistics, top_pages, sessions_to_transactions,
    mine_association_rules, build_transition_matrix, frequent_paths,
)
from src.clustering import (
    evaluate_kmeans, fit_best_kmeans, fit_dbscan, fit_hierarchical,
    cluster_personas, add_tsne, shap_cluster_summary, _clustering_features,
)
from src.recommendation import NavigationRecommender
from src.visualization import (
    hourly_traffic, status_distribution, top_urls_chart, session_duration_violin,
    cluster_scatter, tsne_plot, transition_heatmap, rules_network, sankey_navigation,
    save_all_charts,
)

pio.templates.default = config.PLOTLY_TEMPLATE
pd.set_option("display.max_columns", 20)
print("Project root:", PROJECT_ROOT)
"""
    ),
    md(
        """---
# Phase 1 — Business Understanding

## What is Web Usage Mining?
**Web usage mining** applies data mining to *usage* data (server logs, proxies, client traces) to discover **navigation patterns**, **user segments**, and **actionable rules** for personalization, content optimization, and infrastructure planning.

## Business Problem
NASA’s public web mirror (1995) generated millions of heterogeneous requests (HTML, images, missions content). Stakeholders need to understand:
- **Where** users go (popular missions, shuttle countdown, history)
- **How** they navigate (paths, transitions, sessions)
- **Who** behaves similarly (clusters / personas)

## Objectives & Success Criteria
| Objective | Metric |
|-----------|--------|
| Reconstruct server sessions | 30-minute timeout (paper default) |
| Discover co-access patterns | Association rules (support, confidence, lift) |
| Segment behaviors | Silhouette / Davies–Bouldin for clustering |
| Predict next content area | Transition probabilities + rule-based hybrid |
| Deploy insights | Streamlit dashboard for exploration |

## Stakeholders
Content strategists, webmasters, marketing/analytics, IT capacity planners, researchers.

## Constraints & Risks
- **IP ≠ user** (proxies, shared hosts) — identity ambiguity ([paper §3.1.1](846183.846188.pdf))
- **Missing cache hits** — underestimated activity
- **Legacy logs** — no cookies / user IDs
- **Privacy** — IPs are pseudonymous identifiers (ethical handling required)

## Expected Business Impact
Improved content placement, reduced bounce on mission pages, informed CDN/cache policy, prototype recommendation engine for related NASA topics.
"""
    ),
    md("---\n# Phase 2 — Data Understanding"),
    code(
        """# Load parsed logs (cached parquet after first run)
# Tip: use sample_per_file=500_000 for faster iteration on laptops
requests = load_logs_to_dataframe(sample_per_file=None, use_cache=True)
print(f"Shape: {requests.shape}")
requests.head(3)
"""
    ),
    code(
        """# Data quality snapshot
mal_jul = malformed_rate(config.LOG_FILES[0])
mal_aug = malformed_rate(config.LOG_FILES[1])
print(f"Estimated malformed lines — Jul: {mal_jul:.4%}, Aug: {mal_aug:.4%}")
print(requests.describe(include='all').T.head(12))
print("\\nMissing bytes:", requests['bytes'].isna().mean())
print("Duplicate rows:", requests.duplicated(subset=['host','timestamp','url']).sum())
"""
    ),
    code(
        """fig = hourly_traffic(requests, "Hourly Traffic — Combined Jul/Aug 1995")
fig.show()
save_all_charts(fig, "nb_hourly_traffic")
"""
    ),
    code(
        """fig = status_distribution(requests)
fig.show()
"""
    ),
    code(
        """# Temporal & method analysis
daily = requests.groupby(requests['timestamp'].dt.date).size()
display(daily.describe())
method_mix = requests['method'].value_counts()
display(method_mix)
"""
    ),
    md(
        """**Business insight:** Traffic exhibits strong diurnal structure; status `304` indicates caching — consistent with paper discussion of invisible cache hits. Peak hours guide batch jobs & staffing for ops teams.
"""
    ),
    md("---\n# Phase 3 — Data Preparation"),
    code(
        """sessions, features = load_or_build_sessions(requests, use_cache=True)
features, scaler, pca, X = prepare_modeling_matrix(features)
print("Sessions:", len(sessions), "| Server sessions:", len(features))
features.describe().T
"""
    ),
    code(
        """fig = session_duration_violin(features)
fig.show()
"""
    ),
    md(
        """### Preprocessing justification
- **30-minute gap** sessionization aligns with Cooley et al. (2000) and HCI literature cited therein.
- **Bot filtering** removes crawlers and extreme RPM hosts (extension beyond paper).
- **Page categories** abstract URLs into interpretable content areas for scalable pattern mining.
"""
    ),
    md("---\n# Phase 4 — Modeling"),
    md("## A) Statistical & Traffic Analysis"),
    code(
        """stats = traffic_statistics(requests)
pd.Series(stats)
"""
    ),
    code(
        """pages = top_pages(sessions, 20)
fig = top_urls_chart(pages)
fig.show()
"""
    ),
    md("## B) Association Rule Mining (Apriori + FP-Growth)"),
    code(
        """transactions = sessions_to_transactions(sessions)
rules = mine_association_rules(transactions, use_cache=True)
rules[['antecedents','consequents','support','confidence','lift','leverage','conviction']].head(10)
"""
    ),
    code(
        """fig = rules_network(rules)
fig.show()
"""
    ),
    md("## C) Clustering — KMeans, DBSCAN, Hierarchical"),
    code(
        """km_eval = evaluate_kmeans(X)
display(km_eval)
km, labels, _ = fit_best_kmeans(X)
features['cluster'] = labels
fig = cluster_scatter(features)
fig.show()
"""
    ),
    code(
        """_, db_labels = fit_dbscan(X)
_, hc_labels = fit_hierarchical(X, n_clusters=km.n_clusters)
personas = cluster_personas(features, labels)
personas
"""
    ),
    code(
        """shap_df = shap_cluster_summary(X, labels)
shap_df
"""
    ),
    md("## D) Sequential Pattern Mining"),
    code(
        """P, state_labels = build_transition_matrix(sessions, use_cache=True)
paths = frequent_paths(sessions)
display(paths.head(10))
fig = transition_heatmap(P, state_labels)
fig.show()
fig2 = sankey_navigation(sessions)
fig2.show()
"""
    ),
    md("## E) Recommendation Engine (Extension)"),
    code(
        """rec = NavigationRecommender(P, state_labels, rules)
rec.recommend('shuttle', top_k=5)
"""
    ),
    md("---\n# Phase 5 — Evaluation"),
    code(
        """# Comparison with paper (qualitative + metric table)
comparison = pd.DataFrame([
    {"aspect": "Session timeout", "paper": "30 minutes", "this_project": f"{config.SESSION_TIMEOUT_MINUTES} min"},
    {"aspect": "User ID", "paper": "IP / cookies / heuristics", "this_project": "host field (IP or hostname)"},
    {"aspect": "Pattern types", "paper": "Association, sequential, clusters", "this_project": "Same + Markov + hybrid rec"},
    {"aspect": "Data scope", "paper": "General survey + examples", "this_project": "NASA Jul+Aug 1995 full logs"},
])
comparison
"""
    ),
    code(
        """print("Best KMeans silhouette:",
      km_eval.loc[km_eval['silhouette'].idxmax(), 'silhouette'])
print("Rules mined:", len(rules))
"""
    ),
    md(
        """### Limitations
Scores differ from the paper because it is a **survey**, not a single benchmark on NASA logs. Our lift/support reflect **category-level baskets** and aggressive bot filtering. Silhouette depends on feature scaling and k selection.

### Ethics & Privacy
Server logs contain **identifiable hosts**. Production systems require anonymization, retention limits, and opt-out compliance (GDPR/CCPA). Do not deploy raw IPs in public dashboards.
"""
    ),
    md(
        """---
# MAXIMUM BONUS MARKS — Extensions (1–14)

| Bonus | Module | Deliverable |
|-------|--------|-------------|
| 1 | `model_comparison.py` | Apriori vs FP-Growth; KMeans/DBSCAN/Hierarchical radar & bars |
| 2 | `features_advanced.py` | User + session behavioral features with business docs |
| 3 | `bonus_viz.py` | Sankey, funnel, chord, UMAP, calendar heatmaps |
| 4 | `personas.py` | Six persona cards with actions |
| 5–6 | `recommendation.py` | Markov + rules + sequential SmartRecommendationEngine |
| 7 | `explainability.py` | SHAP, cluster & rule narratives |
| 8 | `ablation.py` | Before/after preprocessing & features |
| 9 | `executive.py` | Executive KPI JSON |
| 10 | `streamlit_app.py` | 8-page enterprise UI |
| 11–14 | `executive.py` | Architecture, ethics, reproducibility, future work |
"""
    ),
    code(
        """from src.bonus_pipeline import run_bonus_extensions
from src.features_advanced import FEATURE_DOCS
import json

bonus = run_bonus_extensions(requests=requests, sessions=sessions, features=features, use_cache=True)
pd.DataFrame(FEATURE_DOCS.items(), columns=['Feature', 'Business Value'])
"""
    ),
    code(
        """# BONUS 1 — Model comparison dashboard
comp = json.loads((config.REPORTS_DIR / 'model_comparison.json').read_text())
display(pd.DataFrame(comp['association']))
display(pd.DataFrame(comp['clustering']))
from IPython.display import HTML
HTML((config.CHARTS_DIR / 'model_comparison_radar.html').read_text())
"""
    ),
    code(
        """# BONUS 4 — Personas
personas = json.loads((config.PERSONAS_PATH).read_text())
for p in personas:
    print(f"## {p['name']} ({p['share']:.1%})\\n{p['actions']}\\n")
"""
    ),
    code(
        """# BONUS 6 — Smart recommendations
from src.recommendation import SmartRecommendationEngine
rec = SmartRecommendationEngine.from_artifacts(paths)
pd.DataFrame([{'current':'shuttle', **r} for r in rec.recommend('shuttle', 5)])
"""
    ),
    code(
        """# BONUS 8 — Ablation
abl = json.loads((config.REPORTS_DIR / 'ablation_study.json').read_text())
pd.DataFrame(abl['ablation_results'])
"""
    ),
    md(
        """---
# Phase 6 — Deployment

Run the Streamlit app:

```bash
cd project
streamlit run app/streamlit_app.py
```

Or execute the full pipeline:

```bash
python run_pipeline.py
```

**Scalability:** chunked parsing, parquet caching, optional sampling. Cloud: containerize app, store artifacts in object storage, serve API behind auth.

---
## References
1. Cooley, R., Srivastava, J., Deshpande, M., Tan, P. N. (2000). Web Usage Mining: Discovery and Applications of Usage Patterns from Web Data.
2. NASA HTTP Server Logs — July & August 1995 (public domain benchmark).
"""
    ),
]

notebook = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.11.0"},
    },
    "cells": cells,
}

NB_PATH.parent.mkdir(parents=True, exist_ok=True)
NB_PATH.write_text(json.dumps(notebook, indent=1), encoding="utf-8")
print("Wrote", NB_PATH)
