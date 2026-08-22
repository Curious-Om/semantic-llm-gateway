"""
M4-T5 reproducibility verification script.

Runs the benchmark twice against fresh gateway instances, comparing
deterministic properties between runs.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmarks.runner import run_benchmark
from benchmarks.report import aggregate_results, build_report, write_reports, render_markdown


GATEWAY_URL = "http://127.0.0.1:8000"


def wait_for_gateway(url, timeout=120):
    """Wait until the gateway responds."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f"{url}/", timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


def start_fresh_gateway():
    """Start a fresh gateway process with mock provider and in-memory cache."""
    env = os.environ.copy()
    env["ACTIVE_PROVIDER"] = "mock"
    env["REDIS_ENABLED"] = "false"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not wait_for_gateway(GATEWAY_URL):
        proc.kill()
        raise RuntimeError("Gateway failed to start.")
    return proc


def stop_gateway(proc):
    """Kill the gateway process."""
    proc.kill()
    proc.wait()
    # Wait a moment for port to free
    time.sleep(1)


def run_one_benchmark(run_name):
    """Start a fresh gateway, run the benchmark, stop the gateway, return raw results."""
    print(f"\n--- Starting fresh gateway for {run_name} ---")
    proc = start_fresh_gateway()
    print(f"Gateway started (PID {proc.pid})")

    # Verify it's truly fresh: /metrics should show 0 requests
    try:
        resp = urllib.request.urlopen(f"{GATEWAY_URL}/metrics", timeout=5)
        metrics = json.loads(resp.read().decode())
        print(f"  Pre-run metrics: total_requests={metrics.get('total_requests', '?')}")
        assert metrics.get("total_requests", -1) == 0, \
            f"Gateway not fresh! total_requests={metrics.get('total_requests')}"
    except Exception as e:
        stop_gateway(proc)
        raise RuntimeError(f"Pre-run metrics check failed: {e}")

    print(f"Running benchmark ({run_name})...")
    results = run_benchmark(base_url=GATEWAY_URL)
    print(f"Completed {len(results)} requests, errors={sum(1 for r in results if r['error'])}")

    stop_gateway(proc)
    print(f"Gateway stopped for {run_name}")
    return results


def compare_deterministic(stats1, stats2):
    """Compare all deterministic fields between two aggregate stat dicts. Returns (pass, diffs)."""
    diffs = []

    # Performance counts (not latency)
    for field in ["total_requests", "successful_requests", "failed_requests"]:
        v1 = stats1["performance"][field]
        v2 = stats2["performance"][field]
        if v1 != v2:
            diffs.append(f"performance.{field}: {v1} vs {v2}")

    # Cache efficiency (all fields are deterministic)
    for field in ["exact_cache_hits", "semantic_cache_hits", "cache_misses",
                   "total_cache_lookups", "cache_hit_rate"]:
        v1 = stats1["cache_efficiency"][field]
        v2 = stats2["cache_efficiency"][field]
        if v1 != v2:
            diffs.append(f"cache_efficiency.{field}: {v1} vs {v2}")

    # Provider usage
    for field in ["provider_calls", "provider_calls_avoided"]:
        v1 = stats1["provider_usage"][field]
        v2 = stats2["provider_usage"][field]
        if v1 != v2:
            diffs.append(f"provider_usage.{field}: {v1} vs {v2}")

    # Optimization (cost estimates are deterministic given same hit/miss counts)
    for field in ["cost_per_call_assumption", "estimated_cost_without_cache",
                   "estimated_cost_with_cache", "estimated_cost_reduction",
                   "cost_reduction_percentage"]:
        v1 = stats1["optimization"][field]
        v2 = stats2["optimization"][field]
        if v1 != v2:
            diffs.append(f"optimization.{field}: {v1} vs {v2}")

    # Category breakdown (counts and hit_rate, not latency)
    for cat in ["repeated", "similar", "unique"]:
        for field in ["total", "cache_hits", "cache_misses", "hit_rate"]:
            v1 = stats1["category_breakdown"][cat][field]
            v2 = stats2["category_breakdown"][cat][field]
            if v1 != v2:
                diffs.append(f"category_breakdown.{cat}.{field}: {v1} vs {v2}")

    return (len(diffs) == 0, diffs)


def verify_first_occurrences(raw_results):
    """
    Verify that unique prompts miss, and repeated/similar prompts hit.
    """
    issues = []
    for r in raw_results:
        prompt = r["prompt"]
        category = r["category"]
        resp = r["response"]
        cache_hit = resp and resp.get("cache_hit", False)

        if category == "unique" and cache_hit:
            issues.append(f"  idx={r['index']} prompt={prompt[:50]!r} UNEXPECTED cache_hit=True for unique category")
        elif category == "repeated" and not cache_hit:
            issues.append(f"  idx={r['index']} prompt={prompt[:50]!r} EXPECTED cache_hit=True for repeated category")
        elif category == "similar" and not cache_hit:
            issues.append(f"  idx={r['index']} prompt={prompt[:50]!r} EXPECTED cache_hit=True for similar category")

    return issues


def main():
    # Run 1
    results1 = run_one_benchmark("Run 1")
    stats1 = aggregate_results(results1)

    # Run 2
    results2 = run_one_benchmark("Run 2")
    stats2 = aggregate_results(results2)

    # Verify first-occurrence misses
    print("\n=== First-Occurrence Verification ===")
    issues1 = verify_first_occurrences(results1)
    issues2 = verify_first_occurrences(results2)
    if issues1:
        print("Run 1 first-occurrence issues:")
        for i in issues1:
            print(i)
    else:
        print("Run 1: All first occurrences correctly miss cache. PASS")

    if issues2:
        print("Run 2 first-occurrence issues:")
        for i in issues2:
            print(i)
    else:
        print("Run 2: All first occurrences correctly miss cache. PASS")

    # Compare deterministic fields
    print("\n=== Deterministic Reproducibility ===")
    passed, diffs = compare_deterministic(stats1, stats2)
    if passed:
        print("All deterministic fields match between Run 1 and Run 2. PASS")
    else:
        print("FAIL — differences found:")
        for d in diffs:
            print(f"  {d}")

    # Report latency variability
    print("\n=== Latency Comparison (non-deterministic, informational) ===")
    print(f"  Run 1: avg={stats1['performance']['avg_latency_ms']:.3f}ms "
          f"min={stats1['performance']['min_latency_ms']:.3f}ms "
          f"max={stats1['performance']['max_latency_ms']:.3f}ms")
    print(f"  Run 2: avg={stats2['performance']['avg_latency_ms']:.3f}ms "
          f"min={stats2['performance']['min_latency_ms']:.3f}ms "
          f"max={stats2['performance']['max_latency_ms']:.3f}ms")

    # Print key stats
    print("\n=== Key Stats (Run 1 = Run 2) ===")
    print(f"  Total requests:        {stats1['performance']['total_requests']}")
    print(f"  Exact cache hits:      {stats1['cache_efficiency']['exact_cache_hits']}")
    print(f"  Semantic cache hits:   {stats1['cache_efficiency']['semantic_cache_hits']}")
    print(f"  Cache misses:          {stats1['cache_efficiency']['cache_misses']}")
    print(f"  Cache hit rate:        {stats1['cache_efficiency']['cache_hit_rate']}")
    print(f"  Provider calls:        {stats1['provider_usage']['provider_calls']}")
    print(f"  Provider avoided:      {stats1['provider_usage']['provider_calls_avoided']}")
    print(f"  Cost reduction %:      {stats1['optimization']['cost_reduction_percentage']}%")
    for cat in ["repeated", "similar", "unique"]:
        cs = stats1['category_breakdown'][cat]
        print(f"  {cat}: total={cs['total']} hits={cs['cache_hits']} "
              f"misses={cs['cache_misses']} rate={cs['hit_rate']:.2%}")

    # Overall
    all_pass = passed and not issues1 and not issues2
    print(f"\n=== OVERALL: {'PASS' if all_pass else 'FAIL'} ===")

    if not all_pass:
        sys.exit(1)

    # Save the second run as the baseline (both runs are equivalent)
    print("\n=== Saving baseline report from Run 2 ===")
    config = {
        "base_url": GATEWAY_URL,
        "dataset": "basic_workload.json",
        "provider": "mock",
        "similarity_threshold": "0.85",
        "cost_per_call_assumption": 0.0005,
    }
    report = build_report(results2, config=config)
    paths = write_reports(report, report_name="baseline")
    print(f"  JSON:     {paths['json']}")
    print(f"  Markdown: {paths['markdown']}")


if __name__ == "__main__":
    main()
