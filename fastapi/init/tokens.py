import os
import secrets
import time

import jwt

SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
TTL_SECONDS = 900
MAX_USER_ID = 2147483647


def issue_token(user_id: int, secret: str) -> str:
    payload = {"sub": str(user_id), "exp": int(time.time()) + TTL_SECONDS}
    return jwt.encode(payload, secret, algorithm="HS256")


def read_token(token: str, secret: str) -> int | None:
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
        sub = payload["sub"]
        if not (sub.isascii() and sub.isdigit()):
            return None
        user_id = int(sub)
    except (jwt.InvalidTokenError, ValueError):
        return None
    return user_id if 1 <= user_id <= MAX_USER_ID else None
