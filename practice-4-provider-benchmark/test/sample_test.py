import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]  # the project, and fake_llm.py next to this file

from fake_llm import FakeLLM  # noqa: E402
from providers import Provider, load_providers, make_client  # noqa: E402
from bench import MAX_TOKENS, SYSTEM_PROMPT, ask, benchmark  # noqa: E402
from report import CSV_COLUMNS, choose_provider, write_csv  # noqa: E402


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.llm = FakeLLM(api_key="sk-sample", reply=lambda body: "پاسخ نمونه").start()
        self.provider = Provider("homa", self.llm.base_url, "HOMA_API_KEY", "homa-flash", 15000, 60000)
        self.patch = mock.patch.dict(os.environ, {"HOMA_API_KEY": "sk-sample"}, clear=True)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.llm.stop()

    def test_step1_load_providers(self):
        providers = load_providers(ROOT / "providers.json")
        self.assertEqual([p.name for p in providers], ["simorgh", "qoqnoos", "homa"])

    def test_step2_make_client(self):
        self.assertEqual(make_client(self.provider).api_key, "sk-sample")

    def test_step3_ask_sends_question(self):
        ask(self.provider, make_client(self.provider), "  مدارک را چطور به‌روز کنم؟ ")
        body = self.llm.chat_requests[-1]["body"]
        self.assertEqual(body["messages"], [{"role": "system", "content": SYSTEM_PROMPT},
                                            {"role": "user", "content": "مدارک را چطور به‌روز کنم؟"}])
        self.assertEqual((body["model"], body["temperature"], body["max_completion_tokens"]), ("homa-flash", 0, MAX_TOKENS))

    def test_step4_ask_builds_answer(self):
        self.llm.script({"prompt_tokens": 1000, "completion_tokens": 500})
        answer = ask(self.provider, make_client(self.provider), "مدارک را چطور به‌روز کنم؟")
        self.assertEqual((answer.provider, answer.text, answer.cost), ("homa", "پاسخ نمونه", 45.0))

    def test_step5_benchmark(self):
        rows = benchmark([self.provider], {"homa": make_client(self.provider)}, ["سؤال اول", "سؤال دوم"])
        self.assertEqual((rows[0]["provider"], rows[0]["requests"], rows[0]["failures"]), ("homa", 2, 0))

    def test_step6_write_csv(self):
        rows = [{"provider": "homa", "model": "homa-flash", "requests": 2, "failures": 0,
                 "avg_latency_ms": 120.5, "avg_cost": 0.42, "total_cost": 0.84}]
        with tempfile.TemporaryDirectory() as tmp:
            write_csv(rows, Path(tmp) / "benchmark.csv")
            header = (Path(tmp) / "benchmark.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header, ",".join(CSV_COLUMNS))

    def test_step7_choose_provider_and_main(self):
        rows = [{"provider": "simorgh", "model": "simorgh-chat-3", "requests": 6, "failures": 0,
                 "avg_latency_ms": 300.0, "avg_cost": 0.9, "total_cost": 5.4},
                {"provider": "qoqnoos", "model": "qoqnoos-large", "requests": 6, "failures": 0,
                 "avg_latency_ms": 700.0, "avg_cost": 0.5, "total_cost": 3.0},
                {"provider": "homa", "model": "homa-flash", "requests": 6, "failures": 0,
                 "avg_latency_ms": 1100.0, "avg_cost": 0.1, "total_cost": 0.6}]
        self.assertEqual(choose_provider(rows), "qoqnoos")
        import json
        import main
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "providers.json"
            config.write_text(json.dumps([{"name": "homa", "base_url": self.llm.base_url, "api_key_env": "HOMA_API_KEY",
                                           "model": "homa-flash", "input_per_million": 15000,
                                           "output_per_million": 60000}]), encoding="utf-8")
            self.assertEqual(main.run(providers_path=config, csv_path=Path(tmp) / "benchmark.csv"), "homa")
            self.assertEqual(len(list(csv.DictReader((Path(tmp) / "benchmark.csv").open(encoding="utf-8")))), 1)


if __name__ == "__main__":
    unittest.main()
