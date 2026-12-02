"""Project configuration and paths."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
CHARTS_DIR = OUTPUT_DIR / "charts"
MODELS_DIR = OUTPUT_DIR / "models"
FIGURES_DIR = OUTPUT_DIR / "figures"
REPORTS_DIR = OUTPUT_DIR / "reports"

LOG_FILES = [
    DATA_DIR / "NASA_access_log_Jul95",
    DATA_DIR / "NASA_access_log_Aug95",
]

PARSED_LOG_PATH = OUTPUT_DIR / "parsed_requests.parquet"
SESSIONS_PATH = OUTPUT_DIR / "sessions.parquet"
SESSION_FEATURES_PATH = OUTPUT_DIR / "session_features.parquet"
ASSOCIATION_RULES_PATH = OUTPUT_DIR / "association_rules.parquet"
CLUSTER_LABELS_PATH = OUTPUT_DIR / "cluster_labels.parquet"
TRANSITION_MATRIX_PATH = OUTPUT_DIR / "transition_matrix.npy"
RECOMMENDATIONS_PATH = OUTPUT_DIR / "recommendations.json"
USER_FEATURES_PATH = OUTPUT_DIR / "user_features.parquet"
ADVANCED_FEATURES_PATH = OUTPUT_DIR / "session_features_advanced.parquet"
MODEL_COMPARISON_PATH = REPORTS_DIR / "model_comparison.json"
PERSONAS_PATH = REPORTS_DIR / "user_personas.json"
ABLATION_PATH = REPORTS_DIR / "ablation_study.json"
EXECUTIVE_KPIS_PATH = REPORTS_DIR / "executive_kpis.json"
REPRODUCIBILITY_PATH = REPORTS_DIR / "reproducibility.json"

# Paper-aligned sessionization (Cooley et al., 2000)
SESSION_TIMEOUT_MINUTES = 30

# Processing: set None for full dataset; int for reproducible subsample per log file
SAMPLE_ROWS_PER_FILE = None  # e.g. 500_000 for faster dev runs

CHUNK_SIZE = 250_000

# Bot / noise heuristics
BOT_REQUESTS_PER_MINUTE = 120
BOT_MIN_SESSION_REQUESTS = 500

# Association rule mining
MIN_SUPPORT = 0.002
MIN_CONFIDENCE = 0.25
MIN_LIFT = 1.1
TOP_N_RULES = 40

# Clustering
N_CLUSTERS_RANGE = range(2, 9)
RANDOM_STATE = 42

# Visual theme
PLOTLY_TEMPLATE = "plotly_dark"
COLOR_SEQUENCE = [
    "#636EFA", "#EF553B", "#00CC96", "#AB63FA",
    "#FFA15A", "#19D3F3", "#FF6692", "#B6E880",
]

for d in (CHARTS_DIR, MODELS_DIR, FIGURES_DIR, REPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)
