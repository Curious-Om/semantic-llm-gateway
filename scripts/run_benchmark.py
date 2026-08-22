#!/usr/bin/env python3
"""
Benchmark execution script.

Runs the full benchmark workflow: loads a dataset, drives requests against
a live gateway instance, aggregates results, and writes both JSON and
Markdown reports.

Usage:
    python scripts/run_benchmark.py [--base-url URL] [--dataset PATH] [--report-name NAME]

Defaults assume a local Docker Compose stack at http://localhost:8000
and the basic_workload.json dataset.
"""

import argparse
import os
import sys

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmarks.runner import run_benchmark, DEFAULT_BASE_URL, DEFAULT_DATASET
from benchmarks.report import build_report, render_markdown, write_reports


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Semantic LLM Gateway benchmark suite."
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Gateway base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--dataset",
        default=DEFAULT_DATASET,
        help=f"Path to benchmark dataset JSON (default: {DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--report-name",
        default="baseline",
        help="Name for the output report files (default: baseline)",
    )
    parser.add_argument(
        "--cost-per-call",
        type=float,
        default=0.0005,
        help="Estimated cost per provider call for cost-reduction estimates (default: 0.0005)",
    )
    args = parser.parse_args()

    print(f"=== Semantic LLM Gateway Benchmark ===")
    print(f"Base URL:  {args.base_url}")
    print(f"Dataset:   {args.dataset}")
    print(f"Report:    {args.report_name}")
    print()

    # Step 1: Run the benchmark
    print("Running benchmark...")
    raw_results = run_benchmark(
        base_url=args.base_url,
        dataset_path=args.dataset,
    )
    print(f"Completed {len(raw_results)} requests.")
    errors = [r for r in raw_results if r["error"] is not None]
    if errors:
        print(f"WARNING: {len(errors)} request(s) failed.")
    print()

    # Step 2: Build the report
    config = {
        "base_url": args.base_url,
        "dataset": os.path.basename(args.dataset),
        "provider": os.environ.get("ACTIVE_PROVIDER", "unknown"),
        "similarity_threshold": os.environ.get("SIMILARITY_THRESHOLD", "0.85"),
        "cost_per_call_assumption": args.cost_per_call,
    }
    report = build_report(
        raw_results,
        config=config,
        cost_per_call=args.cost_per_call,
    )

    # Step 3: Write reports
    paths = write_reports(report, report_name=args.report_name)
    print(f"JSON report: {paths['json']}")
    print(f"Markdown report: {paths['markdown']}")
    print()

    # Step 4: Print Markdown summary to stdout
    md = render_markdown(report)
    print(md)


if __name__ == "__main__":
    main()
