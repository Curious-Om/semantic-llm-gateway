# Benchmark Report

## Configuration

- **Timestamp**: 2026-08-22T11:44:20+0530
- **base_url**: http://127.0.0.1:8000
- **dataset**: basic_workload.json
- **provider**: mock
- **similarity_threshold**: 0.85
- **cost_per_call_assumption**: 0.0005

## Performance Summary

| Metric | Value |
| :--- | ---: |
| Total Requests | 25 |
| Successful | 25 |
| Failed | 0 |
| Avg Latency | 37.660 ms |
| Min Latency | 2.528 ms |
| Max Latency | 375.897 ms |
| Throughput | 26.55 req/s |

## Cache Efficiency

| Metric | Value |
| :--- | ---: |
| Exact Cache Hits | 9 |
| Semantic Cache Hits | 8 |
| Cache Misses | 8 |
| Cache Hit Rate | 68.00% |

## Provider Usage

| Metric | Value |
| :--- | ---: |
| Provider Calls | 8 |
| Provider Calls Avoided | 17 |

## Estimated Cost Optimization

> **Note:** Cost estimates are based on an assumed cost of \$0.0005 per provider call. These are *estimates*, not measured real spend.

| Metric | Value |
| :--- | ---: |
| Est. Cost Without Cache | \$0.012500 |
| Est. Cost With Cache | \$0.004000 |
| Est. Cost Reduction | \$0.008500 |
| Cost Reduction | 68.00% |

## Category Breakdown

| Category | Total | Hits | Misses | Hit Rate | Avg Latency |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Repeated | 9 | 9 | 0 | 100.00% | 14.359 ms |
| Similar | 8 | 8 | 0 | 100.00% | 28.830 ms |
| Unique | 8 | 0 | 8 | 0.00% | 72.703 ms |
