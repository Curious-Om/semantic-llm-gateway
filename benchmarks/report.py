"""
Benchmark report generator: aggregates raw runner output into structured
performance reports in both JSON and Markdown formats.
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


# Default estimated cost per provider call (used for cost-reduction estimates)
DEFAULT_COST_PER_CALL = 0.0005

REPORTS_DIR = Path(__file__).parent / "reports"


def aggregate_results(
    raw_results: List[Dict[str, Any]],
    cost_per_call: float = DEFAULT_COST_PER_CALL,
) -> Dict[str, Any]:
    """
    Compute aggregate statistics from raw per-request benchmark results.

    Returns a dict with performance, cache efficiency, provider usage,
    and optimization metrics.
    """
    total = len(raw_results)
    successful = [r for r in raw_results if r["error"] is None]
    failed = [r for r in raw_results if r["error"] is not None]

    # Latency stats (only for successful requests)
    latencies = [r["latency_ms"] for r in successful]
    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
    else:
        avg_latency = min_latency = max_latency = 0.0

    # Cache classification
    exact_hits = 0
    semantic_hits = 0
    cache_misses = 0

    for r in successful:
        resp = r["response"]
        if resp is None:
            continue
        cache_hit = resp.get("cache_hit", False)
        source = resp.get("source", "")
        similarity = resp.get("similarity_score", 0.0)

        if cache_hit and source == "cache":
            # Distinguish exact vs semantic based on similarity score
            if similarity >= 1.0:
                exact_hits += 1
            else:
                semantic_hits += 1
        else:
            cache_misses += 1

    total_cache_lookups = exact_hits + semantic_hits + cache_misses
    cache_hit_rate = (
        (exact_hits + semantic_hits) / total_cache_lookups
        if total_cache_lookups > 0
        else 0.0
    )

    # Provider usage
    provider_calls = cache_misses  # Every miss triggers a provider call
    provider_calls_avoided = exact_hits + semantic_hits

    # Cost estimates
    estimated_cost_without_cache = total * cost_per_call
    estimated_cost_with_cache = provider_calls * cost_per_call
    estimated_cost_reduction = estimated_cost_without_cache - estimated_cost_with_cache
    cost_reduction_pct = (
        (estimated_cost_reduction / estimated_cost_without_cache * 100)
        if estimated_cost_without_cache > 0
        else 0.0
    )

    # Per-category breakdown
    category_stats: Dict[str, Dict[str, Any]] = {}
    for cat in ("repeated", "similar", "unique"):
        cat_results = [r for r in successful if r["category"] == cat]
        cat_latencies = [r["latency_ms"] for r in cat_results]
        cat_hits = sum(
            1
            for r in cat_results
            if r["response"] and r["response"].get("cache_hit", False)
        )
        cat_total = len(cat_results)
        category_stats[cat] = {
            "total": cat_total,
            "cache_hits": cat_hits,
            "cache_misses": cat_total - cat_hits,
            "hit_rate": cat_hits / cat_total if cat_total > 0 else 0.0,
            "avg_latency_ms": (
                round(sum(cat_latencies) / len(cat_latencies), 3)
                if cat_latencies
                else 0.0
            ),
        }

    # Throughput
    total_time_ms = sum(latencies) if latencies else 0.0
    throughput = (
        len(successful) / (total_time_ms / 1000) if total_time_ms > 0 else 0.0
    )

    return {
        "performance": {
            "total_requests": total,
            "successful_requests": len(successful),
            "failed_requests": len(failed),
            "avg_latency_ms": round(avg_latency, 3),
            "min_latency_ms": round(min_latency, 3),
            "max_latency_ms": round(max_latency, 3),
            "throughput_rps": round(throughput, 2),
        },
        "cache_efficiency": {
            "exact_cache_hits": exact_hits,
            "semantic_cache_hits": semantic_hits,
            "cache_misses": cache_misses,
            "total_cache_lookups": total_cache_lookups,
            "cache_hit_rate": round(cache_hit_rate, 4),
        },
        "provider_usage": {
            "provider_calls": provider_calls,
            "provider_calls_avoided": provider_calls_avoided,
        },
        "optimization": {
            "cost_per_call_assumption": cost_per_call,
            "estimated_cost_without_cache": round(estimated_cost_without_cache, 6),
            "estimated_cost_with_cache": round(estimated_cost_with_cache, 6),
            "estimated_cost_reduction": round(estimated_cost_reduction, 6),
            "cost_reduction_percentage": round(cost_reduction_pct, 2),
        },
        "category_breakdown": category_stats,
    }


def build_report(
    raw_results: List[Dict[str, Any]],
    config: Optional[Dict[str, Any]] = None,
    cost_per_call: float = DEFAULT_COST_PER_CALL,
) -> Dict[str, Any]:
    """
    Build a full benchmark report including configuration, aggregated
    results, and a timestamp.
    """
    stats = aggregate_results(raw_results, cost_per_call=cost_per_call)

    report: Dict[str, Any] = {
        "benchmark_configuration": config or {},
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "results": stats,
    }
    return report


def render_markdown(report: Dict[str, Any]) -> str:
    """
    Render a benchmark report as a human-readable Markdown summary.
    """
    cfg = report.get("benchmark_configuration", {})
    ts = report.get("timestamp", "N/A")
    r = report["results"]
    perf = r["performance"]
    cache = r["cache_efficiency"]
    prov = r["provider_usage"]
    opt = r["optimization"]
    cats = r["category_breakdown"]

    lines = [
        "# Benchmark Report",
        "",
        "## Configuration",
        "",
        f"- **Timestamp**: {ts}",
    ]
    for k, v in cfg.items():
        lines.append(f"- **{k}**: {v}")
    lines.append("")

    lines.extend([
        "## Performance Summary",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Total Requests | {perf['total_requests']} |",
        f"| Successful | {perf['successful_requests']} |",
        f"| Failed | {perf['failed_requests']} |",
        f"| Avg Latency | {perf['avg_latency_ms']:.3f} ms |",
        f"| Min Latency | {perf['min_latency_ms']:.3f} ms |",
        f"| Max Latency | {perf['max_latency_ms']:.3f} ms |",
        f"| Throughput | {perf['throughput_rps']:.2f} req/s |",
        "",
    ])

    lines.extend([
        "## Cache Efficiency",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Exact Cache Hits | {cache['exact_cache_hits']} |",
        f"| Semantic Cache Hits | {cache['semantic_cache_hits']} |",
        f"| Cache Misses | {cache['cache_misses']} |",
        f"| Cache Hit Rate | {cache['cache_hit_rate']:.2%} |",
        "",
    ])

    lines.extend([
        "## Provider Usage",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Provider Calls | {prov['provider_calls']} |",
        f"| Provider Calls Avoided | {prov['provider_calls_avoided']} |",
        "",
    ])

    lines.extend([
        "## Estimated Cost Optimization",
        "",
        f"> **Note:** Cost estimates are based on an assumed cost of "
        f"\\${opt['cost_per_call_assumption']:.4f} per provider call. "
        f"These are *estimates*, not measured real spend.",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Est. Cost Without Cache | \\${opt['estimated_cost_without_cache']:.6f} |",
        f"| Est. Cost With Cache | \\${opt['estimated_cost_with_cache']:.6f} |",
        f"| Est. Cost Reduction | \\${opt['estimated_cost_reduction']:.6f} |",
        f"| Cost Reduction | {opt['cost_reduction_percentage']:.2f}% |",
        "",
    ])

    lines.extend([
        "## Category Breakdown",
        "",
        "| Category | Total | Hits | Misses | Hit Rate | Avg Latency |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for cat_name in ("repeated", "similar", "unique"):
        cs = cats.get(cat_name, {})
        lines.append(
            f"| {cat_name.capitalize()} "
            f"| {cs.get('total', 0)} "
            f"| {cs.get('cache_hits', 0)} "
            f"| {cs.get('cache_misses', 0)} "
            f"| {cs.get('hit_rate', 0):.2%} "
            f"| {cs.get('avg_latency_ms', 0):.3f} ms |"
        )
    lines.append("")

    return "\n".join(lines)


def write_reports(
    report: Dict[str, Any],
    output_dir: Optional[str] = None,
    report_name: str = "baseline",
) -> Dict[str, str]:
    """
    Write both JSON and Markdown reports to disk.

    Returns a dict with paths to the written files.
    """
    out_dir = Path(output_dir) if output_dir else REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"{report_name}.json"
    md_path = out_dir / f"{report_name}.md"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    md_content = render_markdown(report)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return {"json": str(json_path), "markdown": str(md_path)}
