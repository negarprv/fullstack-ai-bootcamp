"""Benchmark every provider in providers.json on questions.json, save benchmark.csv and print the choice.

Copy .env.example to .env, put the real keys there, then run from this folder:

    python main.py
"""

from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv

from bench import benchmark
from providers import load_providers, make_client
from report import choose_provider, write_csv

HERE = Path(__file__).resolve().parent


def run(providers_path: Path = HERE / "providers.json", questions_path: Path = HERE / "questions.json",
        csv_path: Path = HERE / "benchmark.csv") -> str:
    providers = load_providers(providers_path)
    clients = {provider.name: make_client(provider) for provider in providers}
    questions = json.loads(Path(questions_path).read_text(encoding="utf-8"))
    rows = benchmark(providers, clients, questions)
    write_csv(rows, csv_path)
    return choose_provider(rows)


if __name__ == "__main__":
    load_dotenv(HERE / ".env")
    print(f"chosen provider: {run()}")
