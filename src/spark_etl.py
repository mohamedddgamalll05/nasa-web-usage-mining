"""Distributed ETL for the NASA HTTP logs with PySpark.

Spark port of the pandas pipeline (log_parser.py + preprocessing.py) so the same logic scales
past a single machine's memory:

    raw text logs -> regex parse -> data-quality checks -> cleaning (status, bots, duplicates)
    -> sessionization (30-min inactivity, window functions) -> session features -> Parquet

Usage:
    python -m src.spark_etl --input data --output outputs/spark            # full run
    python -m src.spark_etl --input data --output outputs/spark --sample 0.1

Semantics intentionally mirror the pandas implementation so results can be cross-checked
(see tests/test_spark_etl.py).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

LOG_REGEX = (r'^(\S+)\s+\S+\s+\S+\s+\[([^\]]+)\]\s+"(\S+)\s+(\S+)\s+([^"]+)"\s+'
             r'(\d{3}|-)\s+(\S+)')
BOT_KEYWORDS = ["bot", "crawler", "spider", "slurp", "archive", "scanner", "curl", "wget", "libwww"]
IMAGE_EXT = [".gif", ".jpg", ".jpeg", ".png", ".ico", ".bmp"]
SESSION_TIMEOUT_SEC = 30 * 60
MAX_SESSION_REQUESTS = 500


def get_spark(app: str = "nasa-web-usage-etl") -> SparkSession:
    return (SparkSession.builder.appName(app)
            .master(os.environ.get("SPARK_MASTER", "local[*]"))
            .config("spark.sql.session.timeZone", "UTC")
            # local mode runs executors inside the driver JVM; the 1g default is too small for
            # sorting 3.4M rows per host window
            .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "4g"))
            .config("spark.sql.execution.arrow.pyspark.enabled", "true")
            .config("spark.sql.shuffle.partitions", os.environ.get("SHUFFLE_PARTITIONS", "64"))
            .getOrCreate())


def parse_logs(raw: DataFrame) -> DataFrame:
    """raw: DataFrame with columns `value` (line) and `source_file`."""
    ex = lambda i: F.regexp_extract("value", LOG_REGEX, i)  # noqa: E731
    url_path = F.lower(F.split(ex(4), r"\?").getItem(0))
    return (raw.select(
        "source_file",
        ex(1).alias("host"),
        F.to_timestamp(ex(2), "dd/MMM/yyyy:HH:mm:ss Z").alias("timestamp"),
        ex(3).alias("method"),
        ex(4).alias("url"),
        F.when(ex(6) != "-", ex(6).cast("int")).alias("status"),
        F.when(ex(7) != "-", ex(7).cast("long")).alias("bytes"),
        F.regexp_extract(url_path, r"(\.[a-z0-9]+)$", 1).alias("extension"),
    ).withColumn("is_image", F.col("extension").isin(IMAGE_EXT))
     .withColumn("parsed_ok", (F.col("host") != "") & F.col("timestamp").isNotNull()))


def page_category(url_col):
    u = F.lower(url_col)
    return (F.when(u.contains("/shuttle/"), "shuttle")
             .when(u.contains("/history/"), "history")
             .when(u.contains("/images/") | u.rlike(r"\.(gif|jpg|jpeg|png)$"), "media")
             .when(F.regexp_replace(u, "/+$", "") == "", "home")
             .when(u.contains("/facts/"), "facts")
             .otherwise("other"))


def clean(parsed: DataFrame) -> DataFrame:
    bot = F.lit(False)
    for kw in BOT_KEYWORDS:
        bot = bot | F.lower("host").contains(kw)
    return (parsed.filter("parsed_ok")
            .filter((F.col("status") >= 100) & (F.col("status") < 600))
            .filter(~bot)
            .dropDuplicates(["host", "timestamp", "method", "url", "status"]))


def sessionize(clean_df: DataFrame, timeout_sec: int = SESSION_TIMEOUT_SEC) -> DataFrame:
    w = Window.partitionBy("host").orderBy("timestamp", "url")
    ts = F.col("timestamp").cast("long")
    gap = ts - F.lag(ts).over(w)
    flagged = clean_df.withColumn("new_session", F.when(gap.isNull() | (gap > timeout_sec), 1).otherwise(0))
    idx = F.sum("new_session").over(w.rowsBetween(Window.unboundedPreceding, Window.currentRow))
    return (flagged.withColumn("session_idx", idx)
            .withColumn("session_id", F.concat_ws("_", "host", F.col("session_idx").cast("string")))
            .withColumn("page_category", page_category(F.col("url"))))


def session_features(sessions: DataFrame) -> DataFrame:
    agg = sessions.groupBy("session_id").agg(
        F.first("host").alias("host"),
        F.count("*").alias("n_requests"),
        F.countDistinct("url").alias("n_unique_urls"),
        F.countDistinct("page_category").alias("n_unique_categories"),
        F.min("timestamp").alias("session_start"),
        F.max("timestamp").alias("session_end"),
        F.sum(F.coalesce("bytes", F.lit(0))).alias("total_bytes"),
        F.avg(F.col("is_image").cast("double")).alias("pct_images"),
        F.avg((F.col("status") == 200).cast("double")).alias("pct_success"),
    )
    dur = F.col("session_end").cast("long") - F.col("session_start").cast("long")
    return (agg.withColumn("duration_sec", F.greatest(dur, F.lit(0)))
            .withColumn("requests_per_min", F.when(F.col("duration_sec") > 0,
                        F.col("n_requests") / (F.col("duration_sec") / 60)).otherwise(F.col("n_requests")))
            .withColumn("bounce", (F.col("n_requests") == 1).cast("int"))
            .withColumn("revisit_ratio", 1 - F.col("n_unique_urls") / F.col("n_requests"))
            .withColumn("hour", F.hour("session_start"))
            .withColumn("dow", F.dayofweek("session_start"))
            .filter(F.col("n_requests") < MAX_SESSION_REQUESTS))


def quality_report(parsed: DataFrame, cleaned: DataFrame, feats: DataFrame) -> dict:
    p = parsed.agg(
        F.count("*").alias("raw_lines"),
        F.sum(F.col("parsed_ok").cast("int")).alias("parsed_lines"),
        F.sum(F.col("bytes").isNull().cast("int")).alias("null_bytes"),
        F.sum(((F.col("status") < 100) | (F.col("status") >= 600) | F.col("status").isNull()).cast("int")).alias("invalid_status"),
        F.countDistinct("host").alias("distinct_hosts_raw"),
    ).first().asDict()
    c = cleaned.agg(F.count("*").alias("clean_rows"), F.countDistinct("host").alias("distinct_hosts")).first().asDict()
    s = feats.agg(F.count("*").alias("sessions"), F.avg("n_requests").alias("avg_requests_per_session"),
                  F.avg("bounce").alias("bounce_rate")).first().asDict()
    report = {**p, **c, **s}
    report["malformed_rate"] = 1 - report["parsed_lines"] / report["raw_lines"] if report["raw_lines"] else None
    report["null_bytes_rate"] = report["null_bytes"] / report["raw_lines"] if report["raw_lines"] else None
    report["rows_removed_by_cleaning"] = report["parsed_lines"] - report["clean_rows"]
    return report


def write_parquet(df: DataFrame, path: Path, partition_by=None) -> str:
    """Spark writer; on Windows without Hadoop native libs (winutils) fall back to pandas/pyarrow."""
    try:
        w = df.write.mode("overwrite")
        (w.partitionBy(*partition_by) if partition_by else w).parquet(str(path))
        return "spark"
    except Exception as exc:  # typically UnsatisfiedLinkError NativeIO$Windows on plain Windows
        if os.name != "nt":
            raise
        path.parent.mkdir(parents=True, exist_ok=True)
        df.toPandas().to_parquet(str(path) + ".parquet", index=False)
        return f"pandas-fallback ({type(exc).__name__})"


def run(input_dir: Path, output_dir: Path, sample: float | None = None) -> dict:
    spark = get_spark()
    t0 = time.perf_counter()
    files = sorted(str(p) for p in input_dir.glob("NASA_access_log_*") if p.is_file() and p.suffix == "")
    if not files:
        raise FileNotFoundError(f"No NASA_access_log_* files in {input_dir}")
    raw = spark.read.text(files).withColumn("source_file", F.regexp_extract(F.input_file_name(), r"([^/\\]+)$", 1))
    if sample:
        raw = raw.sample(fraction=sample, seed=42)
    parsed = parse_logs(raw).cache()
    cleaned = clean(parsed)
    sessions = sessionize(cleaned)
    feats = session_features(sessions).cache()
    report = quality_report(parsed, cleaned, feats)
    report["writer"] = write_parquet(feats, output_dir / "session_features")
    report["runtime_sec"] = round(time.perf_counter() - t0, 1)
    report["spark_version"] = spark.version
    report["sample_fraction"] = sample
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "data_quality_report.json").write_text(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", type=Path, default=Path("data"))
    ap.add_argument("--output", type=Path, default=Path("outputs/spark"))
    ap.add_argument("--sample", type=float, default=None, help="Fraction of lines to sample, e.g. 0.1")
    a = ap.parse_args()
    print(json.dumps(run(a.input, a.output, a.sample), indent=2, default=str))
