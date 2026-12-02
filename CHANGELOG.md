# Changelog

## 2.0.0 — Portfolio release (AI-assisted, reviewed by the author)
- **Added `src/spark_etl.py`.** PySpark port of parsing, cleaning, bot filtering and 30-minute sessionization, using Window functions. It writes Parquet and a `data_quality_report.json`. On Windows without Hadoop native libraries it falls back to a pandas Parquet writer.
- **Added tests.** `tests/test_spark_etl.py` (4 tests) and `tests/test_log_parser.py` (3 tests) run on synthetic logs with known session boundaries. All 7 pass with PySpark 3.5.5 and Java 17.
- **Rewrote the README.** It now has an architecture diagram, the verified raw-line count (3,461,613), a disclosure of the sampled run, and limitations.
- **Removed third-party NASA branding images and the hot-linked logo.** The dashboard uses a neutral inline icon instead.
- **Replaced hard-coded local interpreter paths** in the `.bat` helpers with portable commands.
- **Excluded from the repository:** raw logs, derived Parquet and model files, and the stub `report.pdf`.
- Notebook outputs: local absolute paths were replaced with placeholders. One plot cell that was manually interrupted in the original run now shows a note pointing to the saved chart instead of a KeyboardInterrupt traceback. No results were altered.
- The full-data Spark run needed more memory than the 1 GB default, so `spark.driver.memory` is now configurable via `SPARK_DRIVER_MEMORY` (default 4g). The run on all 3,461,613 lines completed in 125 s; the report is in `outputs/reports/spark_data_quality_report.json`.

## 1.0.0 — Course submission (author's work)
- CRISP-DM pipeline in pandas: log parsing, bot filtering, sessionization, feature engineering.
- Apriori vs FP-Growth, K-Means/DBSCAN/Agglomerative clustering, Markov navigation and recommender, SHAP explainability, ablation study.
- 11-page Streamlit dashboard and the final notebook.
