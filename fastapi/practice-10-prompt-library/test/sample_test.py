import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import create_app


class PromptExamples(unittest.TestCase):
    def setUp(self):
        self.public = {"id": 7, "title": "کوتاه", "text": "یک عنوان بنویس", "kind": "title"}
        seed = {7: {**self.public, "note": "draft"}}
        self.client = TestClient(create_app(seed))
        self.addCleanup(self.client.close)

    def test_step_1_read_public_fields(self):
        response = self.client.get("/v1/prompts/7")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.public)
        self.assertEqual(self.client.get("/v1/prompts/8").status_code, 404)

    def test_step_2_list_filtered_prompts(self):
        path = "/v1/prompts"
        self.assertEqual(self.client.get(path + "?kind=title").json(), [self.public])
        self.assertEqual(self.client.get(path + "?kind=body").json(), [])
        self.assertEqual(self.client.get(path + "?limit=0").status_code, 422)

    def test_step_3_create_prompt(self):
        payload = {"title": "  خانه ", "text": "متراژ را بنویس", "kind": "body"}
        result = self.client.post("/v1/prompts", json=payload)
        self.assertEqual(result.status_code, 201)
        item = result.json()
        self.assertEqual(item["title"], "خانه")
        self.assertEqual(self.client.get(f"/v1/prompts/{item['id']}").json(), item)
        payload["text"] = " "
        self.assertEqual(self.client.post("/v1/prompts", json=payload).status_code, 422)

    def test_step_4_edit_title_only(self):
        result = self.client.patch("/v1/prompts/7", json={"title": "تازه"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {**self.public, "title": "تازه"})
        self.assertEqual(self.client.patch("/v1/prompts/7", json={}).status_code, 422)

    def test_step_5_delete_prompt_twice(self):
        result = self.client.delete("/v1/prompts/7")
        self.assertEqual(result.status_code, 204)
        self.assertEqual(result.content, b"")
        self.assertEqual(self.client.delete("/v1/prompts/7").status_code, 404)
