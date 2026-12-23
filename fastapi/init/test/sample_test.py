import os
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import jwt
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SANDBOX = TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{SANDBOX.name}/sample.db"
os.environ["JWT_SECRET"] = "sample-only-" * 4
import tokens  # noqa: E402
from main import app  # noqa: E402

FORM = {"username": "melika", "password": "example123"}


def tearDownModule():
    SANDBOX.cleanup()


class SampleTests(unittest.TestCase):
    def test_step1_issue_signed_token(self):
        token = tokens.issue_token(17, tokens.SECRET)
        payload = jwt.decode(token, tokens.SECRET, algorithms=["HS256"])
        self.assertEqual(payload["sub"], "17")
        self.assertGreater(payload["exp"], time.time())

    def test_step2_validate_and_expire_token(self):
        self.assertEqual(tokens.read_token(tokens.issue_token(2, tokens.SECRET), tokens.SECRET), 2)
        expired = jwt.encode({"sub": "2", "exp": 1}, tokens.SECRET, algorithm="HS256")
        self.assertIsNone(tokens.read_token(expired, tokens.SECRET))

    def test_step3_register_a_new_account_only_once(self):
        with TestClient(app) as client:
            self.assertEqual(client.post("/register", json=FORM).status_code, 201)
            self.assertEqual(client.post("/register", json=FORM).status_code, 409)

    def test_step4_sign_in_with_password(self):
        with TestClient(app) as client:
            data = dict(FORM, username="sima")
            client.post("/register", json=data)
            reply = client.post("/login", data=data)
            self.assertEqual(reply.status_code, 200)
            self.assertEqual(reply.json()["token_type"], "bearer")
            self.assertEqual(client.post("/login", data=dict(data, password="wrong")).status_code, 401)

    def test_step5_return_own_profile_only_with_token(self):
        with TestClient(app) as client:
            data = dict(FORM, username="sahar")
            profile = client.post("/register", json=data).json()
            token = client.post("/login", data=data).json()["access_token"]
            reply = client.get("/me", headers={"Authorization": f"Bearer {token}"})
            self.assertEqual(reply.json(), profile)
            self.assertEqual(client.get("/me").status_code, 401)
