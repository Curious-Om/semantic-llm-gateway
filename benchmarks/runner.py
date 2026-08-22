"""
Benchmark runner: loads a dataset and sequentially issues POST /query
HTTP requests against a live gateway instance, recording per-request
latency and response fields for later aggregation.
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import urllib.request
import urllib.error


DEFAULT_BASE_URL = "http://localhost:8000"
DEFAULT_DATASET = str(
    Path(__file__).parent / "datasets" / "basic_workload.json"
)


def load_dataset(dataset_path: str) -> List[Dict[str, str]]:
    """Load a benchmark dataset from a JSON file."""
    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or not data:
        raise ValueError(f"Dataset must be a non-empty JSON array: {dataset_path}")
    for i, entry in enumerate(data):
        if "prompt" not in entry or "category" not in entry:
            raise ValueError(f"Dataset entry {i} missing 'prompt' or 'category'")
    return data


def send_query(base_url: str, prompt: str, timeout: float = 30.0) -> Dict[str, Any]:
    """
    Send a POST /query request to the gateway and return the parsed
    JSON response body.
    """
    url = f"{base_url.rstrip('/')}/query"
    payload = json.dumps({"question": prompt}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body)


def run_benchmark(
    base_url: str = DEFAULT_BASE_URL,
    dataset_path: str = DEFAULT_DATASET,
    timeout: float = 30.0,
) -> List[Dict[str, Any]]:
    """
    Execute the benchmark dataset against a live gateway instance.

    Returns a list of per-request result dicts, each containing:
      - index: int (0-based position in dataset)
      - prompt: str
      - category: str (repeated/similar/unique)
      - latency_ms: float (wall-clock request time)
      - response: dict (raw gateway response body)
      - error: Optional[str] (error message if the request failed)
    """
    dataset = load_dataset(dataset_path)
    results: List[Dict[str, Any]] = []

    for i, entry in enumerate(dataset):
        prompt = entry["prompt"]
        category = entry["category"]
        error_msg: Optional[str] = None
        response: Optional[Dict[str, Any]] = None

        start = time.perf_counter()
        try:
            response = send_query(base_url, prompt, timeout=timeout)
        except Exception as exc:
            error_msg = str(exc)
        elapsed_ms = (time.perf_counter() - start) * 1000

        result: Dict[str, Any] = {
            "index": i,
            "prompt": prompt,
            "category": category,
            "latency_ms": round(elapsed_ms, 3),
            "response": response,
            "error": error_msg,
        }
        results.append(result)

    return results
