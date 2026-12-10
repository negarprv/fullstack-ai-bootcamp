"""Suggest a title for every ad in ads.json and save the batch report to report.json.

Copy .env.example to .env, fill in your provider, then run from this folder:

    python main.py
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx2
from dotenv import load_dotenv

from llm_client import build_payload, parse_result, post_chat
from report import build_report
from settings import load_settings

HERE = Path(__file__).resolve().parent


def run(ads_path: Path = HERE / "ads.json", prices_path: Path = HERE / "prices.json",
        report_path: Path = HERE / "report.json") -> dict:
    settings = load_settings()
    ads = json.loads(Path(ads_path).read_text(encoding="utf-8"))
    prices = json.loads(Path(prices_path).read_text(encoding="utf-8"))
    results = []
    with httpx2.Client() as client:
        for ad in ads:
            payload = build_payload(settings.model, ad["text"])
            data, latency_ms = post_chat(client, settings, payload)
            results.append(parse_result(data, latency_ms))
    report = build_report(settings.model, results, prices)
    Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    load_dotenv(HERE / ".env")
    report = run()
    print(f"{report['requests']} titles, total cost {report['total_cost']} toman")
    print(f"average latency {report['avg_latency_ms']} ms, truncated answers {report['truncated']}")
