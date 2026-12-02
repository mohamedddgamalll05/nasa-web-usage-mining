"""Unit tests for the PySpark ETL on hand-made log lines (no real data needed)."""
import pytest

pyspark = pytest.importorskip("pyspark")
from src import spark_etl  # noqa: E402

LINES = [
    # host A: two requests 5 min apart -> 1 session; third request 2h later -> new session
    'a.example.com - - [01/Jul/1995:00:00:01 -0400] "GET /shuttle/countdown/ HTTP/1.0" 200 3985',
    'a.example.com - - [01/Jul/1995:00:05:01 -0400] "GET /images/logo.gif HTTP/1.0" 200 -',
    'a.example.com - - [01/Jul/1995:02:05:01 -0400] "GET /history/apollo/ HTTP/1.0" 200 1204',
    # exact duplicate of the first line -> removed by cleaning
    'a.example.com - - [01/Jul/1995:00:00:01 -0400] "GET /shuttle/countdown/ HTTP/1.0" 200 3985',
    # bot host -> removed
    'crawler.bot.net - - [01/Jul/1995:00:00:09 -0400] "GET / HTTP/1.0" 200 7074',
    # malformed line -> counted as malformed
    'this is not a log line',
    # host B: single request -> bounce session
    'b.example.org - - [01/Jul/1995:00:10:00 -0400] "GET / HTTP/1.0" 304 0',
]


@pytest.fixture(scope="module")
def spark():
    s = spark_etl.get_spark("test")
    yield s
    s.stop()


@pytest.fixture(scope="module")
def frames(spark):
    raw = spark.createDataFrame([(l, "NASA_access_log_Jul95") for l in LINES], ["value", "source_file"])
    parsed = spark_etl.parse_logs(raw)
    cleaned = spark_etl.clean(parsed)
    feats = spark_etl.session_features(spark_etl.sessionize(cleaned))
    return parsed, cleaned, feats


def test_parsing_handles_missing_bytes_and_malformed(frames):
    parsed, _, _ = frames
    assert parsed.filter("parsed_ok").count() == 6
    gif = parsed.filter(parsed.url == "/images/logo.gif").first()
    assert gif.bytes is None and gif.is_image


def test_cleaning_removes_bots_and_duplicates(frames):
    _, cleaned, _ = frames
    assert cleaned.count() == 4
    assert cleaned.filter(cleaned.host.contains("bot")).count() == 0


def test_sessionization_30_minute_timeout(frames):
    _, _, feats = frames
    rows = {r.session_id: r for r in feats.collect()}
    assert len(rows) == 3  # a#1, a#2, b#1
    first = rows["a.example.com_1"]
    assert first.n_requests == 2 and first.duration_sec == 300 and first.pct_images == 0.5
    assert rows["b.example.org_1"].bounce == 1


def test_quality_report(frames):
    parsed, cleaned, feats = frames
    rep = spark_etl.quality_report(parsed, cleaned, feats)
    assert rep["raw_lines"] == 7 and rep["parsed_lines"] == 6
    assert rep["rows_removed_by_cleaning"] == 2 and rep["sessions"] == 3
