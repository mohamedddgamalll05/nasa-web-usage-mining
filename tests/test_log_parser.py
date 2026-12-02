"""Tests for the pandas-side log parser."""
from src.log_parser import parse_line


def test_parses_valid_line():
    rec = parse_line('199.72.81.55 - - [01/Jul/1995:00:00:01 -0400] "GET /history/apollo/ HTTP/1.0" 200 6245')
    assert rec["host"] == "199.72.81.55" and rec["status"] == 200 and rec["bytes"] == 6245
    assert rec["timestamp"].utcoffset().total_seconds() == -4 * 3600


def test_missing_bytes_and_image_flag():
    rec = parse_line('h - - [01/Jul/1995:00:00:01 -0400] "GET /images/NASA-logosmall.gif HTTP/1.0" 304 -')
    assert rec["bytes"] is None and rec["is_image"]


def test_rejects_malformed():
    assert parse_line("garbage") is None
    assert parse_line("") is None
