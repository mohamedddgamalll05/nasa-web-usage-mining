"""NASA Combined Log Format parser with robust error handling."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

import pandas as pd

from .config import (
    BOT_REQUESTS_PER_MINUTE,
    CHUNK_SIZE,
    LOG_FILES,
    PARSED_LOG_PATH,
    SAMPLE_ROWS_PER_FILE,
)

# Combined log: host ident authuser [timestamp] "request" status bytes
LOG_PATTERN = re.compile(
    r'^(?P<host>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<url>\S+)\s+(?P<protocol>[^"]+)"\s+'
    r'(?P<status>\d{3}|-)\s+(?P<bytes>\S+)'
)

TIMESTAMP_FMT = "%d/%b/%Y:%H:%M:%S %z"

IMAGE_EXTENSIONS = {".gif", ".jpg", ".jpeg", ".png", ".ico", ".bmp"}
BOT_HOST_KEYWORDS = (
    "bot", "crawler", "spider", "slurp", "archive", "scanner", "curl", "wget", "libwww"
)


def parse_timestamp(ts: str) -> Optional[datetime]:
    try:
        return datetime.strptime(ts, TIMESTAMP_FMT)
    except ValueError:
        return None


def parse_line(line: str) -> Optional[dict]:
    line = line.strip()
    if not line:
        return None
    m = LOG_PATTERN.match(line)
    if not m:
        return None
    g = m.groupdict()
    ts = parse_timestamp(g["timestamp"])
    if ts is None:
        return None
    try:
        status = int(g["status"]) if g["status"] != "-" else None
    except ValueError:
        status = None
    raw_bytes = g["bytes"]
    if raw_bytes == "-":
        nbytes = None
    else:
        try:
            nbytes = int(raw_bytes)
        except ValueError:
            nbytes = None
    url = g["url"]
    ext = Path(url.split("?")[0]).suffix.lower()
    return {
        "host": g["host"],
        "timestamp": ts,
        "method": g["method"],
        "url": url,
        "protocol": g["protocol"],
        "status": status,
        "bytes": nbytes,
        "extension": ext,
        "is_image": ext in IMAGE_EXTENSIONS,
        "is_html": ext in {"", ".html", ".htm", ".shtml"},
    }


def iter_parsed_lines(path: Path, max_rows: Optional[int] = None) -> Iterator[dict]:
    count = 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            rec = parse_line(line)
            if rec is not None:
                rec["source_file"] = path.name
                yield rec
            count += 1
            if max_rows and count >= max_rows:
                break


def load_logs_to_dataframe(
    log_paths: Optional[list[Path]] = None,
    sample_per_file: Optional[int] = SAMPLE_ROWS_PER_FILE,
    use_cache: bool = True,
) -> pd.DataFrame:
    """Parse raw logs into a unified DataFrame; cache as parquet when complete."""
    if use_cache and PARSED_LOG_PATH.exists():
        return pd.read_parquet(PARSED_LOG_PATH)

    paths = log_paths or LOG_FILES
    frames = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(f"Log file not found: {path}")
        rows = list(iter_parsed_lines(path, max_rows=sample_per_file))
        if rows:
            frames.append(pd.DataFrame(rows))

    if not frames:
        raise ValueError("No valid log records parsed.")

    df = pd.concat(frames, ignore_index=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    df["dow"] = df["timestamp"].dt.dayofweek
    df["month"] = df["timestamp"].dt.strftime("%Y-%m")

    if use_cache:
        df.to_parquet(PARSED_LOG_PATH, index=False)
    return df


def malformed_rate(path: Path, sample_lines: int = 100_000) -> float:
    """Estimate fraction of lines that fail parsing."""
    bad = good = 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= sample_lines:
                break
            if parse_line(line):
                good += 1
            else:
                bad += 1
    total = good + bad
    return bad / total if total else 0.0


def flag_bots(df: pd.DataFrame) -> pd.Series:
    """Heuristic bot/noise flags per host."""
    pat = "|".join(BOT_HOST_KEYWORDS)
    host_bot_name = df["host"].str.contains(pat, case=False, na=False, regex=True)
    rpm = (
        df.groupby("host")["timestamp"]
        .apply(lambda s: len(s) / max((s.max() - s.min()).total_seconds() / 60, 1e-6))
    )
    high_rpm_hosts = set(rpm[rpm > BOT_REQUESTS_PER_MINUTE].index)
    host_high_rpm = df["host"].isin(high_rpm_hosts)
    return host_bot_name | host_high_rpm
