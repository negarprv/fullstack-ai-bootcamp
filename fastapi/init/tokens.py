import os
import secrets

SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
TTL_SECONDS = 900


def issue_token(user_id: int, secret: str) -> str:
    """TODO 1: sign a short-lived HS256 token for this account."""
    raise NotImplementedError


def read_token(token: str, secret: str) -> int | None:
    """TODO 2: return the user ID, or None for an invalid token."""
    raise NotImplementedError
