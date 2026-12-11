import os
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]  # the project, and fake_llm.py next to this file

from fake_llm import FakeLLM  # noqa: E402
from config import ConfigError  # noqa: E402
from assistant import AssistantError, ProductAssistant, load_product, system_prompt  # noqa: E402

PRODUCT = load_product(ROOT / "product.json")
KEY = "sk-digi-sample"
SYSTEM = {"role": "system", "content": system_prompt(PRODUCT)}


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.llm = FakeLLM(api_key=KEY, reply=lambda body: "پاسخ نمونه").start()
        env = {"LLM_BASE_URL": self.llm.base_url, "LLM_API_KEY": KEY, "LLM_MODEL": "product-qa"}
        self.patch = mock.patch.dict(os.environ, env, clear=True)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.llm.stop()

    def test_step1_config_from_environment(self):
        ProductAssistant(PRODUCT).ask("وزنش چقدر است؟")
        with mock.patch.dict(os.environ, {"LLM_API_KEY": ""}):
            with self.assertRaises(ConfigError):
                ProductAssistant(PRODUCT)

    def test_step2_messages_and_memory(self):
        bot = ProductAssistant(PRODUCT)
        bot.ask("باتری‌اش چند ساعت است؟")
        bot.ask("شارژ کاملش چقدر طول می‌کشد؟")
        self.assertEqual(self.llm.chat_requests[-1]["body"]["messages"], [
            SYSTEM,
            {"role": "user", "content": "باتری‌اش چند ساعت است؟"},
            {"role": "assistant", "content": "پاسخ نمونه"},
            {"role": "user", "content": "شارژ کاملش چقدر طول می‌کشد؟"},
        ])

    def test_step3_failed_request_keeps_history(self):
        self.llm.script(500)
        bot = ProductAssistant(PRODUCT)
        with self.assertRaises(AssistantError):
            bot.ask("رنگ سفید دارد؟")
        self.assertEqual(bot.history, [])

    def test_step4_temperature_and_limit(self):
        ProductAssistant(PRODUCT, temperature=0.5, max_tokens=80).ask("گارانتی دارد؟")
        body = self.llm.chat_requests[-1]["body"]
        self.assertEqual((body["temperature"], body["max_completion_tokens"]), (0.5, 80))

    def test_step5_cost_and_blank_question(self):
        self.llm.script({"prompt_tokens": 1000, "completion_tokens": 250})
        bot = ProductAssistant(PRODUCT)
        self.assertEqual(bot.ask("قیمتش؟").cost, 160.0)
        with self.assertRaises(ValueError):
            bot.ask("   ")

    def test_step6_truncated_reply(self):
        self.llm.script({"content": "این هدفون سی‌وهشت ساعت", "finish_reason": "length"})
        self.assertTrue(ProductAssistant(PRODUCT).ask("دربارهٔ باتری بگو").truncated)


if __name__ == "__main__":
    unittest.main()
