#!/usr/bin/env python
"""Run only BONUS 1–14 extensions (requires base parquet artifacts or full parse)."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.bonus_pipeline import run_bonus_extensions  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sample", type=int, default=None)
    p.add_argument("--no-cache", action="store_true")
    args = p.parse_args()
    print("Running bonus extensions...")
    run_bonus_extensions(sample_per_file=args.sample, use_cache=not args.no_cache)
    print("Done. See outputs/reports/bonus_summary.json")


if __name__ == "__main__":
    main()
