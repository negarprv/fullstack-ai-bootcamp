import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import httpx2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]  # the project, and fake_llm.py next to this file

from fake_llm import FakeLLM  # noqa: E402
from settings import Settings, load_settings  # noqa: E402
from llm_client import SYSTEM_PROMPT, ChatResult, build_payload, parse_result, post_chat  # noqa: E402
from report import build_report, request_cost  # noqa: E402

ENV = {"LLM_BASE_URL": "https://llm.divar.example/v1", "LLM_API_KEY": "sk-divar", "LLM_MODEL": "title-model"}
SETTINGS = Settings(base_url="https://llm.divar.example/v1", api_key="sk-divar", model="title-model")
PRICES = {"input_per_million": 60000, "output_per_million": 240000}
ANSWER = {"choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "پراید ۱۳۱ مدل ۹۸"}}],
          "usage": {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}}


class SampleTests(unittest.TestCase):
    def test_step1_load_settings(self):
        with mock.patch.dict(os.environ, ENV, clear=False):
            self.assertEqual(load_settings(), SETTINGS)

    def test_step2_build_payload(self):
        payload = build_payload("title-model", "مبل راحتی")
        self.assertEqual(payload["messages"][0], {"role": "system", "content": SYSTEM_PROMPT})
        self.assertEqual(payload["max_completion_tokens"], 40)

    def test_step3_post_chat(self):
        client = httpx2.Client(transport=httpx2.MockTransport(lambda request: httpx2.Response(200, json=ANSWER)))
        data, latency_ms = post_chat(client, SETTINGS, build_payload("title-model", "مبل راحتی"))
        self.assertEqual(data, ANSWER)
        self.assertIsInstance(latency_ms, float)

    def test_step4_parse_result(self):
        result = parse_result(ANSWER, 120.5)
        self.assertEqual(result, ChatResult("پراید ۱۳۱ مدل ۹۸", "stop", 100, 10, 120.5))

    def test_step5_request_cost(self):
        self.assertAlmostEqual(request_cost(ChatResult("t", "stop", 100, 10, 1.0), PRICES), 8.4, places=2)

    def test_step6_build_report_and_main(self):
        report = build_report("title-model", [ChatResult("الف", "stop", 100, 10, 100.0),
                                              ChatResult("ب", "length", 50, 40, 300.0)], PRICES)
        self.assertEqual(report["requests"], 2)
        self.assertEqual(report["truncated"], 1)
        with FakeLLM(api_key="sk-divar", reply=lambda body: "عنوان پیشنهادی") as llm, \
                tempfile.TemporaryDirectory() as tmp:
            env = {**ENV, "LLM_BASE_URL": llm.base_url}
            with mock.patch.dict(os.environ, env, clear=False):
                import main
                main.run(report_path=Path(tmp) / "report.json")
            saved = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["requests"], 5)


if __name__ == "__main__":
    unittest.main()
