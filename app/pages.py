"""Page renderers — filled layouts, Plotly-first charts, no empty containers."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app import components as ui
from app.chart_helpers import (
    CHART_HEIGHT,
    calendar_heatmap_proxy,
    daily_from_requests,
    embed_chart_if_allowed,
    hourly_from_requests,
    method_bar,
    status_pie,
    transition_heatmap_fig,
)
from app.utils import (
    REPORTS_DIR,
    _df_hash,
    agg_category_paths,
    agg_daily_requests,
    agg_host_activity,
    agg_hourly_requests,
    agg_requests_per_user,
    agg_sessions_per_user,
    agg_top_urls,
    get_recommender,
    load_rules,
    pipeline_ready,
)


def _kpis(data: dict) -> dict:
    return data.get("executive_kpis", {})


def _allow_embed(data: dict) -> bool:
    return bool(data.get("allow_embed", False))


def page_mission_overview(data: dict) -> None:
    ui.hero_overview()
    ui.page_header("Mission Overview", "Executive telemetry · traffic intelligence · mission KPIs")
    if not pipeline_ready():
        ui.insight_action(
            "Pipeline Required",
            "Artifacts are not on disk yet.",
            "Run `python run_pipeline.py` from the project folder.",
        )
        return

    kpis = _kpis(data)
    ui.telemetry_row([
        {"label": "Total Users", "value": f"{kpis.get('total_users', 0):,}", "icon": "👤", "description": "Unique hosts"},
        {"label": "Total Sessions", "value": f"{kpis.get('total_sessions', 0):,}", "icon": "📡", "description": "30-min sessions"},
        {"label": "Total Requests", "value": f"{kpis.get('total_requests', 0):,}", "icon": "📊", "description": "HTTP hits"},
        {"label": "Avg Session", "value": f"{kpis.get('avg_session_duration_sec', 0):.1f}s", "icon": "⏱", "description": "Mean duration"},
        {"label": "Bounce Rate", "value": f"{kpis.get('bounce_rate', 0):.1%}", "icon": "⚠", "variant": "red", "description": "Single-hit"},
    ])

    req = data.get("requests")
    top_n = data.get("top_urls", 10)
    c1, c2 = st.columns(2)
    with c1:
        if req is not None and not req.empty:
            ui.chart_heading("Traffic Over Time", "Daily request volume")
            ui.render_plotly(
                px.line(agg_daily_requests(_df_hash(req), req), x="date", y="requests", title=""),
            )
        else:
            ui.insight_action("Traffic", "No request sample loaded.", "Switch to Balanced or Full Analysis mode.")
    with c2:
        if req is not None and not req.empty:
            top = agg_top_urls(_df_hash(req), req, top_n)
            ui.chart_heading(f"Top {top_n} Pages", "Most requested URLs")
            ui.render_plotly(px.bar(top, x="count", y="url", orientation="h", title=""))
        else:
            ui.insight_action("Top Pages", "URL ranking needs parsed requests.", "Run pipeline or increase sample size.")

    c1, c2 = st.columns(2)
    with c1:
        if req is not None and not req.empty:
            if not embed_chart_if_allowed("hourly_traffic", CHART_HEIGHT, _allow_embed(data)):
                ui.chart_heading("Hourly Traffic", "Requests by hour of day")
                ui.render_plotly(hourly_from_requests(req))
        else:
            ui.insight_card("Hourly Pattern", "Peak traffic hour helps schedule server capacity and content releases.")
    with c2:
        paths = kpis.get("most_common_paths", [])
        if paths:
            ui.chart_heading("Top Navigation Paths", "Sequential category patterns")
            ui.render_plotly(
                px.bar(pd.DataFrame(paths).head(data.get("top_paths", 10)), x="count", y="pattern", orientation="h", title=""),
            )
        else:
            ui.insight_action("Paths", "Path mining runs during pipeline modeling.", "Complete association & sequential mining steps.")

    c1, c2, c3 = st.columns(3)
    with c1:
        ui.insight_card("Mission Status", "NASA Jul–Aug 1995 logs · CRISP-DM sessionization · clustering · rule mining complete.")
    with c2:
        ui.insight_card("Peak Hour", f"Peak at <strong>{kpis.get('peak_traffic_hour', '—')}:00 ET</strong> — align publishing with demand.")
    with c3:
        ui.insight_card("Recommender", "Hybrid Markov + association engine suggests next best page category.")


def page_traffic(data: dict) -> None:
    ui.page_header("Traffic Analytics", "Hourly · daily · status · methods · heatmaps")
    req = data.get("requests")
    if req is None or req.empty:
        ui.insight_action("No Data", "Request parquet missing.", "Run `python run_pipeline.py`.")
        return

    h = _df_hash(req)
    hourly = agg_hourly_requests(h, req)
    peak_h = int(hourly.loc[hourly["count"].idxmax(), "hour"])
    ui.telemetry_row([
        {"label": "Requests", "value": f"{len(req):,}", "icon": "📊"},
        {"label": "Hosts", "value": f"{req['host'].nunique():,}", "icon": "🌐"},
        {"label": "Peak Hour", "value": f"{peak_h}:00", "icon": "⏰", "trend": "Peak", "trend_dir": "up"},
        {"label": "HTTP 200", "value": f"{(req['status'] == 200).mean():.1%}", "icon": "✓"},
    ])

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Hourly Traffic")
        ui.render_plotly(px.bar(hourly, x="hour", y="count", title=""))
    with c2:
        ui.chart_heading("Daily Traffic")
        ui.render_plotly(px.line(agg_daily_requests(h, req), x="date", y="requests", title=""))

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Status Codes")
        ui.render_plotly(status_pie(req, 8))
    with c2:
        mfig = method_bar(req)
        if mfig:
            ui.chart_heading("Request Methods")
            ui.render_plotly(mfig)
        else:
            ui.insight_card("Methods", "GET dominates typical NASA mirror traffic; POST share indicates form interactions.")

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Traffic Heatmap", "Day of week × hour")
        ui.render_plotly(calendar_heatmap_proxy(req))
    with c2:
        if not embed_chart_if_allowed("status_distribution", CHART_HEIGHT, _allow_embed(data)):
            ui.chart_heading("Status Distribution", "Aggregated from current sample")
            ui.render_plotly(status_pie(req, 6))


def page_user_behavior(data: dict) -> None:
    ui.page_header("User Behavior", "Activity · engagement · personas")
    kpis = _kpis(data)
    req, sess = data.get("requests"), data.get("sessions")
    top_n = data.get("top_users", 10)
    h = _df_hash(req) if req is not None else "na"

    ui.telemetry_row([
        {"label": "Users", "value": f"{kpis.get('total_users', 0):,}", "icon": "👤"},
        {"label": "Sessions/User", "value": f"{kpis.get('total_sessions', 0) / max(kpis.get('total_users', 1), 1):.1f}", "icon": "📡"},
        {"label": "Req/User", "value": f"{kpis.get('total_requests', 0) / max(kpis.get('total_users', 1), 1):.0f}", "icon": "📊"},
        {"label": "Bounce", "value": f"{kpis.get('bounce_rate', 0):.1%}", "icon": "⚠", "variant": "red"},
    ])

    c1, c2 = st.columns(2)
    with c1:
        if req is not None:
            ui.chart_heading("Requests per User", f"Top {top_n} hosts")
            ui.render_plotly(
                px.bar(agg_requests_per_user(h, req, top_n), x="requests", y="host", orientation="h", title=""),
            )
        else:
            ui.insight_action("Requests", "Load request sample for host ranking.", "Use Balanced performance mode.")
    with c2:
        if sess is not None and "host" in sess.columns:
            sh = _df_hash(sess)
            ui.chart_heading("Sessions per User", f"Top {top_n} by session count")
            ui.render_plotly(
                px.bar(agg_sessions_per_user(sh, sess, top_n), x="sessions", y="host", orientation="h", title=""),
            )
        else:
            ui.insight_action("Sessions", "Session parquet powers engagement ratios.", "Run pipeline sessionization.")

    personas = data.get("personas", [])
    ui.section_title("Behavioral Personas")
    if personas:
        cols = st.columns(2)
        for i, p in enumerate(personas[:6]):
            with cols[i % 2]:
                ui.persona_card(
                    p["name"], f"{p['sessions']:,} sessions · {p['share']:.1%}",
                    f"{p['characteristics']} — {p['behavior']}", p["actions"],
                )
    else:
        ui.insight_action("Personas", "Six behavioral personas from cluster profiles.", "Run bonus pipeline for persona cards.")

    c1, c2 = st.columns(2)
    with c1:
        ui.insight_action(
            "Engagement",
            "Deep explorers drive longest sessions and highest page depth.",
            "Promote shuttle/history hubs for high-value segments.",
        )
    with c2:
        if not embed_chart_if_allowed("behavior_correlation", CHART_HEIGHT, _allow_embed(data)):
            ui.insight_card(
                "Correlation",
                "Feature correlations highlight which session metrics move together (duration, depth, images).",
            )


def page_session_analysis(data: dict) -> None:
    ui.page_header("Session Analysis", "Duration · depth · bounce · navigation depth")
    feat = data.get("features")
    if feat is None or feat.empty:
        ui.insight_action("Session Features", "session_features.parquet not found.", "Run full pipeline.")
        if embed_chart_if_allowed("session_duration", CHART_HEIGHT, _allow_embed(data)):
            return
        return

    cap = data.get("scatter_cap", 3000)
    sample = feat.sample(min(cap, len(feat)), random_state=42) if len(feat) > cap else feat
    bounce_pct = float(feat["bounce"].mean()) if "bounce" in feat.columns else 0.0

    ui.telemetry_row([
        {"label": "Sessions", "value": f"{len(feat):,}", "icon": "📡"},
        {"label": "Avg Duration", "value": f"{feat['duration_sec'].mean():.0f}s", "icon": "⏱"},
        {"label": "Pages/Session", "value": f"{feat['depth'].mean():.1f}", "icon": "🧭"},
        {"label": "Bounce", "value": f"{bounce_pct:.1%}", "icon": "⚠", "variant": "red"},
    ])

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Session Duration", "Distribution in seconds")
        ui.render_plotly(px.histogram(feat, x="duration_sec", nbins=35, title=""))
    with c2:
        ui.chart_heading("Pages per Session", "Navigation depth")
        ui.render_plotly(px.histogram(feat, x="depth", nbins=20, title=""))

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Requests vs Duration", f"Sample of {len(sample):,} sessions")
        ui.render_plotly(
            px.scatter(sample, x="n_requests", y="duration_sec", color="bounce" if "bounce" in sample.columns else None, title=""),
        )
    with c2:
        ui.insight_action(
            "Bounce Insight",
            f"{bounce_pct:.1%} of sessions are single-hit bounces.",
            "Improve landing pages and internal links for one-page exits.",
        )

    ui.dataframe_preview(feat, "Session Summary", 100)

    c1, c2 = st.columns(2)
    with c1:
        if not embed_chart_if_allowed("session_duration", CHART_HEIGHT, _allow_embed(data)):
            ui.chart_heading("Duration Violin", "From sample distribution")
            ui.render_plotly(px.box(feat, y="duration_sec", title=""))
    with c2:
        if not embed_chart_if_allowed("session_duration_heatmap", CHART_HEIGHT, _allow_embed(data)):
            ui.insight_card("Heatmap", "Duration-by-time heatmaps available in Full Analysis pre-rendered charts.")


def page_navigation_flow(data: dict) -> None:
    ui.page_header("Navigation Flow", "Paths · transitions · Sankey journeys")
    kpis = _kpis(data)
    paths = kpis.get("most_common_paths", [])
    top_n = data.get("top_paths", 10)
    allow = _allow_embed(data)

    c1, c2 = st.columns([2, 1])
    with c1:
        if paths:
            ui.chart_heading("Top Navigation Paths")
            ui.render_plotly(
                px.bar(pd.DataFrame(paths).head(top_n), x="count", y="pattern", orientation="h", title=""),
            )
            ui.dataframe_preview(pd.DataFrame(paths), "Path Summary", 15)
        else:
            ui.insight_action("Paths", "Sequential patterns stored in executive KPIs.", "Re-run pipeline summary export.")
    with c2:
        ui.insight_action(
            "Markov Model",
            "P(next|current) respects visit order for sequential recommendations.",
            "Use Recommendation Engine page to test next-page picks.",
        )

    c1, c2 = st.columns(2)
    with c1:
        fig = transition_heatmap_fig(data.get("max_sankey", 12) or 12)
        if fig:
            ui.chart_heading("Transition Matrix", "Category-to-category probabilities")
            ui.render_plotly(fig)
        else:
            ui.insight_action("Transitions", "Matrix saved as .npy during mining.", "Run pipeline transition step.")
    with c2:
        sess = data.get("sessions")
        if sess is not None:
            top = agg_category_paths(_df_hash(sess), sess, top_n)
            if not top.empty:
                ui.chart_heading("Category Paths", f"Top {len(top)} sequences")
                ui.render_plotly(px.bar(top, x="sessions", y="path", orientation="h", title=""))

    if allow and data.get("max_sankey", 0) > 0:
        if not embed_chart_if_allowed("navigation_sankey", CHART_HEIGHT, True):
            embed_chart_if_allowed("user_journey_sankey", CHART_HEIGHT, True)
    else:
        ui.insight_action(
            "Sankey Diagram",
            "Interactive Sankey is heavy — enabled in Full Analysis with Max Sankey nodes > 0.",
            "Switch performance mode or run pipeline to export HTML charts.",
        )


def page_association_rules(data: dict) -> None:
    ui.page_header("Association Rules", "Support · confidence · lift")
    rules = data.get("rules")
    if rules is None or rules.empty:
        rules = load_rules()
    top_r = data.get("top_rules", 15)
    if rules is None or rules.empty:
        ui.insight_action("No Rules", "Apriori/FP-Growth output missing.", "Run pipeline with MIN_SUPPORT thresholds.")
        embed_chart_if_allowed("association_network", CHART_HEIGHT, _allow_embed(data))
        return

    ui.telemetry_row([
        {"label": "Rules", "value": f"{len(rules):,}", "icon": "🔗"},
        {"label": "Max Lift", "value": f"{rules['lift'].max():.2f}", "icon": "↑", "trend": "Strong", "trend_dir": "up"},
        {"label": "Confidence", "value": f"{rules['confidence'].mean():.1%}", "icon": "◎"},
        {"label": "Support", "value": f"{rules['support'].mean():.3%}", "icon": "◆"},
    ])

    c1, c2 = st.columns(2)
    with c1:
        ui.chart_heading("Lift vs Confidence", "Bubble size = support")
        ui.render_plotly(
            px.scatter(
                rules, x="confidence", y="lift", size="support", color="lift",
                color_continuous_scale=["#0B3D91", "#2563EB", "#60A5FA", "#FC3D21"], title="",
            ),
        )
    with c2:
        top = rules.nlargest(top_r, "lift").copy()
        top["rule"] = top["antecedents"].astype(str) + " → " + top["consequents"].astype(str)
        ui.chart_heading(f"Top {top_r} Rules by Lift")
        ui.render_plotly(px.bar(top, x="lift", y="rule", orientation="h", title=""))

    c1, c2 = st.columns([2, 1])
    with c1:
        cols = [c for c in ["antecedents", "consequents", "support", "confidence", "lift"] if c in rules.columns]
        ui.dataframe_preview(rules[cols], "Frequent Itemsets & Rules", 50)
    with c2:
        ui.insight_action("Interpretation", "High lift = categories co-occur beyond chance.", "Add cross-links between antecedent/consequent pages.")
        ui.insight_card("Mining", "FP-Growth + Apriori validation per Cooley et al. (2000) methodology.")

    if _allow_embed(data):
        embed_chart_if_allowed("association_network", CHART_HEIGHT, True)


def page_sequential_patterns(data: dict) -> None:
    ui.page_header("Sequential Patterns", "Clickstream · transitions · predictions")
    patterns = data.get("pipeline_summary", {}).get("top_sequential_patterns", [])
    top_n = data.get("top_paths", 10)

    c1, c2 = st.columns(2)
    with c1:
        if patterns:
            df = pd.DataFrame(patterns)
            ui.chart_heading("Frequent Sequences")
            if "pattern" in df.columns:
                ui.render_plotly(px.bar(df.head(top_n), x="count", y="pattern", orientation="h", title=""))
            ui.dataframe_preview(df, "Sequence Table", 20)
        else:
            ui.insight_action("Sequences", "Stored in pipeline_summary.json.", "Run sequential path mining.")
    with c2:
        fig = transition_heatmap_fig(12)
        if fig:
            ui.chart_heading("Transition Matrix")
            ui.render_plotly(fig)
        else:
            ui.insight_card("Transitions", "Markov matrix drives next-page recommendations.")

    sess = data.get("sessions")
    if sess is not None:
        top = agg_category_paths(_df_hash(sess), sess, top_n)
        if not top.empty:
            ui.chart_heading("Session Category Paths")
            ui.render_plotly(px.bar(top, x="sessions", y="path", orientation="h", title=""))

    ui.insight_action(
        "Next-Page Logic",
        "Recommendation Engine combines these paths with association rules.",
        "Open Recommendation Engine to simulate user journeys.",
    )


def page_user_segmentation(data: dict) -> None:
    ui.page_header("User Segmentation", "Clusters · personas · interpretation")
    feat, personas = data.get("features"), data.get("personas", [])

    if feat is not None and "cluster" in feat.columns:
        sizes = feat["cluster"].value_counts().reset_index()
        sizes.columns = ["cluster", "sessions"]
        c1, c2 = st.columns(2)
        with c1:
            ui.chart_heading("Cluster Size Distribution")
            ui.render_plotly(px.bar(sizes, x="cluster", y="sessions", title=""))
        with c2:
            ui.chart_heading("Cluster Share")
            ui.render_plotly(px.pie(sizes, names="cluster", values="sessions", hole=0.45, title=""))
        ui.section_title("Cluster Centroids")
        st.dataframe(feat.groupby("cluster").mean(numeric_only=True).round(2), use_container_width=True)
    else:
        ui.insight_action("Clusters", "K-Means labels in cluster_labels.parquet.", "Run clustering stage.")

    ui.section_title("Personas")
    if personas:
        cols = st.columns(2)
        for i, p in enumerate(personas):
            with cols[i % 2]:
                ui.persona_card(p["name"], f"{p['sessions']:,} · {p['share']:.1%}", p["characteristics"], p["actions"])
    else:
        ui.insight_card("Personas", "Six behavioral personas with business playbooks ship with bonus pipeline.")

    c1, c2 = st.columns(2)
    with c1:
        if not embed_chart_if_allowed("cluster_pca", CHART_HEIGHT, _allow_embed(data)):
            ui.insight_action("PCA View", "2D PCA projection of session features.", "Enable Full Analysis for pre-rendered PCA chart.")
    with c2:
        if not embed_chart_if_allowed("cluster_tsne", CHART_HEIGHT, _allow_embed(data)):
            embed_chart_if_allowed("umap_clusters", CHART_HEIGHT, _allow_embed(data)) or ui.insight_card(
                "Embedding", "t-SNE/UMAP plots visualize cluster separation in bonus outputs.",
            )


def page_recommendations(data: dict) -> None:
    ui.page_header("Recommendation Engine", "Hybrid Markov + association + sequential")
    try:
        rec = get_recommender()
    except Exception as e:
        ui.insight_action("Offline", str(e), "Ensure transition matrix and rules exist.")
        return

    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        current = st.selectbox("Current page category", rec.states)
    with c2:
        top_k = st.slider("Top-K recommendations", 1, 8, 5)
    with c3:
        ui.telemetry_kpi("States", str(len(rec.states)), icon="🎯", description="Markov states")

    recs = pd.DataFrame(rec.recommend(current, top_k=top_k))
    c1, c2 = st.columns([2, 1])
    with c1:
        ui.chart_heading("Recommended Next Pages", "Score by source model")
        if not recs.empty and {"item", "score"}.issubset(recs.columns):
            ui.render_plotly(px.bar(recs, x="score", y="item", orientation="h", title=""))
        ui.dataframe_preview(recs, "Recommendation Table", 20)
    with c2:
        ui.insight_action(
            "Explanation",
            f"Scores blend transition probability, rule lift, and path frequency from <strong>{current}</strong>.",
            "Deploy high-score targets as prominent navigation links.",
        )

    ex = REPORTS_DIR / "recommendation_examples.csv"
    if ex.exists():
        ui.dataframe_preview(pd.read_csv(ex), "Example Missions", 30)


def page_model_evaluation(data: dict) -> None:
    ui.page_header("Model Evaluation", "Comparison · SHAP · ablation")
    mc = data.get("model_comparison", {})
    assoc = pd.DataFrame(mc.get("association", [])) if mc.get("association") else pd.DataFrame()
    clust = pd.DataFrame(mc.get("clustering", [])) if mc.get("clustering") else pd.DataFrame()

    sil = "—"
    if not clust.empty and "silhouette" in clust.columns:
        sil = f"{clust['silhouette'].max():.3f}"
    ui.telemetry_row([
        {"label": "Assoc. Algos", "value": str(len(assoc)) if not assoc.empty else "—", "icon": "🔗"},
        {"label": "Cluster Algos", "value": str(len(clust)) if not clust.empty else "—", "icon": "◎"},
        {"label": "Best Silhouette", "value": sil, "icon": "↑"},
        {
            "label": "Rules",
            "value": (
                f"{len(data['rules']):,}"
                if data.get("rules") is not None and not data["rules"].empty
                else "—"
            ),
            "icon": "◆",
        },
    ])

    c1, c2 = st.columns(2)
    with c1:
        ui.section_title("Association Mining")
        if not assoc.empty:
            st.dataframe(assoc, use_container_width=True, hide_index=True)
            if "runtime_sec" in assoc.columns:
                ui.chart_heading("Association Runtime")
                ui.render_plotly(px.bar(assoc, x="algorithm", y="runtime_sec", title=""))
        else:
            ui.insight_card("Association", "Compare Apriori vs FP-Growth runtime and rule counts.")
    with c2:
        ui.section_title("Clustering")
        if not clust.empty:
            st.dataframe(clust, use_container_width=True, hide_index=True)
            if "silhouette" in clust.columns:
                ui.chart_heading("Silhouette by Algorithm")
                ui.render_plotly(px.bar(clust, x="algorithm", y="silhouette", title=""))
        else:
            ui.insight_card("Clustering", "K-Means, DBSCAN, hierarchical compared in bonus pipeline.")

    c1, c2 = st.columns(2)
    with c1:
        if not embed_chart_if_allowed("model_comparison_bars", CHART_HEIGHT, _allow_embed(data)):
            if not assoc.empty and "n_rules" in assoc.columns:
                ui.chart_heading("Rules Discovered")
                ui.render_plotly(px.bar(assoc, x="algorithm", y="n_rules", title=""))
            else:
                ui.insight_card("Comparison", "Bar chart compares algorithm quality after pipeline run.")
    with c2:
        embed_chart_if_allowed("model_comparison_radar", CHART_HEIGHT, _allow_embed(data)) or ui.insight_card(
            "Radar", "Multi-metric radar available in Full Analysis mode.",
        )

    shap = REPORTS_DIR / "shap_importance.csv"
    if shap.exists():
        sdf = pd.read_csv(shap)
        ui.chart_heading("SHAP Feature Importance")
        ui.render_plotly(px.bar(sdf.head(12), x="mean_abs_shap", y="feature", orientation="h", title=""))

    abl = data.get("ablation", {})
    if abl:
        ui.dataframe_preview(pd.DataFrame(abl.get("ablation_results", [])), "Ablation Study", 20)
        if abl.get("insight"):
            st.success(abl["insight"])

    ui.insight_action(
        "Limitations",
        "Host=user proxy; bots filtered heuristically; sample modes approximate full logs.",
        "Report confidence intervals when presenting to stakeholders.",
    )


def page_deployment_insights(data: dict) -> None:
    ui.page_header("Deployment & Insights", "Architecture · ethics · strategy")
    repro, kpis = data.get("reproducibility", {}), _kpis(data)

    c1, c2, c3 = st.columns(3)
    with c1:
        ui.insight_action("Business", "Shuttle/history paths dominate — prioritize content on those hubs.", "Increase internal links from home to high-value sections.")
    with c2:
        ui.insight_action("Privacy", "IP-level logs need anonymization for GDPR production use.", "Hash hosts at ingest; publish ethics appendix.")
    with c3:
        ui.insight_action("Scale", "Parquet cache enables replay of 3M+ requests.", "Containerize pipeline; serve Streamlit read-only from outputs/.")

    if kpis:
        ui.insight_box(
            f"<strong>Executive summary:</strong> {kpis.get('total_users', 0):,} users · "
            f"{kpis.get('total_sessions', 0):,} sessions · bounce {kpis.get('bounce_rate', 0):.1%} · "
            f"peak {kpis.get('peak_traffic_hour', '—')}:00 ET."
        )
        if kpis.get("top_pages"):
            c1, c2 = st.columns(2)
            with c1:
                ui.chart_heading("Priority Destinations")
                tp = pd.DataFrame(kpis["top_pages"])
                ui.render_plotly(px.bar(tp.head(10), x="requests", y="url", orientation="h", title=""))
            with c2:
                ui.dataframe_preview(tp, "Top Pages Table", 10)

    if repro:
        ui.section_title("Deployment Architecture")
        for layer in repro.get("deployment_architecture", {}).get("layers", []):
            st.code(layer, language=None)
        c1, c2 = st.columns(2)
        with c1:
            st.json(repro.get("paper_setup", {}))
        with c2:
            st.json(repro.get("my_setup", {}))
        ui.section_title("Future Research")
        for item in repro.get("future_research", []):
            st.markdown(f"- {item}")
    else:
        ui.insight_action("Architecture", "Reproducibility JSON documents deployment layers.", "Run bonus pipeline module.")

    ethics = REPORTS_DIR / "ethics_privacy.md"
    if ethics.exists():
        ui.section_title("Ethics & Privacy")
        st.markdown(ethics.read_text(encoding="utf-8"))
    else:
        ui.insight_card("Ethics", "See outputs/reports/ethics_privacy.md after pipeline completes.")
