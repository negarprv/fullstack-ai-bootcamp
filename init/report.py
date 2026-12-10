"""The cost of each request in toman, and one report for the whole batch."""

from __future__ import annotations

from llm_client import ChatResult


def request_cost(result: ChatResult, prices: dict) -> float:
    # TODO: step 5
    raise NotImplementedError


def build_report(model: str, results: list[ChatResult], prices: dict) -> dict:
    # TODO: step 6
    raise NotImplementedError
