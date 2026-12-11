"""What the model service charges, and the cost of one reply in toman."""

from __future__ import annotations

PRICES = {"input_per_million": 80000, "output_per_million": 320000}


def reply_cost(prompt_tokens: int, completion_tokens: int) -> float:
    cost = prompt_tokens * PRICES["input_per_million"] + completion_tokens * PRICES["output_per_million"]
    return round(cost / 1_000_000, 2)
