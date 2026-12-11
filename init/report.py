"""The benchmark as a CSV report, and the provider that the product manager's rule picks."""

from __future__ import annotations

import csv
from pathlib import Path

MAX_LATENCY_MS = 800.0
CSV_COLUMNS = ["provider", "model", "requests", "failures", "avg_latency_ms", "avg_cost", "total_cost"]


class NoProviderError(Exception):
    """No provider answered even one benchmark question."""


def write_csv(rows: list[dict], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def choose_provider(rows: list[dict], max_latency_ms: float = MAX_LATENCY_MS) -> str:
    answered = [row for row in rows if row["failures"] < row["requests"]]
    if not answered:
        raise NoProviderError("no provider answered any question")
    fast_enough = [row for row in answered if row["avg_latency_ms"] <= max_latency_ms]
    if fast_enough:
        best = min(fast_enough, key=lambda row: (row["avg_cost"], row["avg_latency_ms"]))
    else:
        best = min(answered, key=lambda row: row["avg_latency_ms"])
    return best["provider"]
