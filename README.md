# Web Usage Mining & Navigation Analytics — NASA HTTP Logs (1995)

An end-to-end clickstream analytics pipeline over the public **NASA Kennedy Space Center web-server logs**: **3,461,613 raw log lines** from July–August 1995.

It turns raw Apache Common Log Format lines into clean requests, **user sessions** and **session-level features**. From those it builds:
- behavioural segments
- association rules
- Markov navigation models
- an interactive Streamlit dashboard

The approach follows the CRISP-DM methodology and reimplements Cooley, Srivastava, Deshpande & Tan (2000), *Web Usage Mining*. The preprocessing has two implementations: **pandas** (the original) and **PySpark** (`src/spark_etl.py`), with a data-quality report.

University Data Mining final project (AASTMT).

## Architecture

```mermaid
flowchart LR
    RAW[Raw NASA logs<br/>3.46M lines] --> PARSE[Regex parse<br/>Common Log Format]
    PARSE --> DQ{{Data-quality checks<br/>malformed lines · status range<br/>duplicates · bot filter}}
    DQ --> CLEAN[(Clean requests<br/>Parquet)]
    CLEAN --> SESS[Sessionization<br/>host + 30-min inactivity gap]
    SESS --> FEAT[(Session features<br/>Parquet)]
    FEAT --> CL[Clustering<br/>K-Means / DBSCAN / Agglomerative]
    FEAT --> AR[Association rules<br/>Apriori vs FP-Growth]
    SESS --> MK[Markov navigation<br/>+ recommender]
    CL & AR & MK --> APP[Streamlit dashboard<br/>11 pages]
    DQ --> REP[data_quality_report.json]
```

## Two ETL implementations

| | pandas (`src/` + `run_pipeline.py`) | PySpark (`src/spark_etl.py`) |
|---|---|---|
| Parsing | `re` per line | `regexp_extract` on DataFrame columns |
| Sessionization | sort + `diff` + `cumsum` per host | `Window.partitionBy("host").orderBy("ts")`: `lag` → new-session flag → cumulative `sum` |
| Output | Parquet cache in `outputs/` | Parquet + `data_quality_report.json` |
| Tests | `tests/test_log_parser.py` | `tests/test_spark_etl.py` (synthetic logs with known session boundaries) |

```bash
# PySpark ETL (Java 17 + pyspark required)
python -m src.spark_etl --input data --output outputs/spark            # full run
python -m src.spark_etl --input data --output outputs/spark --sample 0.1
```

### Full-data PySpark run (all 3.46M lines)

Laptop, `local[*]`, 8 cores, 4 GB driver memory. Report: `outputs/reports/spark_data_quality_report.json`.

| Metric | Value |
|---|---|
| Raw log lines | 3,461,613 |
| Parsed lines | 3,456,704 (**malformed rate 0.14%**) |
| Lines with missing byte count (`-`) | 38,545 (1.1%) |
| Clean requests after status, bot and duplicate rules | 3,451,353 |
| Distinct hosts | 137,769 |
| **Sessions** (30-min inactivity) | **305,681** |
| Avg. requests per session · bounce rate | 11.2 · 9.8% |
| End-to-end runtime | 125 s |

On plain Windows, Spark cannot write files without Hadoop's `winutils`. In that case the session features are written through a pandas/pyarrow fallback, and the report's `writer` field says which path was used.

## Analysis results (pandas pipeline, sampled run)

The committed dashboard artefacts come from a **sampled run**: 299,504 requests, 20,121 hosts, 25,894 sessions. Treat them as illustrative. Re-run `python run_pipeline.py` without `--sample` for full-data figures.

| Output | Sampled-run result |
|---|---|
| Successful responses (2xx/3xx) | 90.7% |
| Association rules (page categories) | 40 |
| Best K-Means | k = 2, silhouette 0.449 (k = 3–4: ≈ 0.25) |

Further analyses:
- Apriori vs FP-Growth runtime comparison
- six behavioural personas
- Markov next-page model
- SHAP explanation of cluster membership
- an ablation study

All are in `notebooks/final_project.ipynb` and `outputs/`.

## Data

The public NASA-HTTP logs come from the [Internet Traffic Archive](https://ita.ee.lbl.gov/html/contrib/NASA-HTTP.html). Logs are **not** included (about 356 MB uncompressed). Download `NASA_access_log_Jul95.gz` and `NASA_access_log_Aug95.gz`, decompress them, and place them in `data/`.

## Quick start

```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt
python run_pipeline.py --sample 500000              # pandas pipeline (fast)
streamlit run app/streamlit_app.py                  # dashboard
pytest -q                                           # Spark tests need Java 17 + pyspark
```

## Key design choices

- **Session timeout:** 30 minutes of inactivity (Cooley et al. §3.1.1). The **user proxy** is the `host` field. Proxies and NAT merge users, which is a known limitation.
- **Bot filtering:** this dataset has no user-agent field, so a heuristic is used. A host is flagged when its name contains crawler keywords (`bot`, `crawler`, `spider`, `wget`, …) or when it exceeds **120 requests per minute** (`src/log_parser.py::flag_bots`).
- **Items for association rules:** coarse page categories (shuttle, history, media, …), to avoid sparse URL-level rules.

## Limitations

- The dashboard figures are from a sample (see above).
- An IP or host is not a person. Sessions are approximations.
- The data is from 1995, so the patterns illustrate the method, not today's web behaviour.

## Reference

Cooley, R., Srivastava, J., Deshpande, M., Tan, P.-N. (2000). *Web Usage Mining: Discovery and Applications of Usage Patterns from Web Data.* SIGKDD Explorations 1(2).

