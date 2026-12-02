#!/usr/bin/env python
"""Run the full NASA Web Usage Mining pipeline from the command line."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.pipeline import run_full_pipeline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="NASA Web Usage Mining Pipeline")
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help="Max rows per log file (default: full dataset)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Recompute all artifacts",
    )
    args = parser.parse_args()
    print("Starting CRISP-DM pipeline...")
    result = run_full_pipeline(
        sample_per_file=args.sample,
        use_cache=not args.no_cache,
    )
    print("Pipeline complete.")
    print(f"  Requests: {len(result['requests']):,}")
    print(f"  Sessions: {result['summary']['n_sessions']:,}")
    print(f"  Rules:    {result['summary']['n_association_rules']}")


if __name__ == "__main__":
    main()
