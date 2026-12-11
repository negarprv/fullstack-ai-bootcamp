"""Conversation memory for Filimo's movie assistant: keep the chat inside the context window."""

from __future__ import annotations

from tokens import conversation_tokens


class ContextOverflowError(Exception):
    """Even the system messages and the newest turn do not fit in the prompt budget."""

    def __init__(self, needed: int, available: int):
        super().__init__(f"needs {needed} tokens but only {available} are available")
        self.needed = needed
        self.available = available


def split_turns(messages: list[dict]) -> tuple[list[dict], list[list[dict]]]:
    system_messages = []
    turns = []
    for message in messages:
        if message["role"] == "system":
            system_messages.append(message)
        elif message["role"] == "user" or not turns:
            turns.append([message])
        else:
            turns[-1].append(message)
    return system_messages, turns


def fit_history(messages: list[dict], context_window: int, reply_budget: int) -> list[dict]:
    prompt_budget = context_window - reply_budget
    system_messages, turns = split_turns(messages)
    history = turns[-1] if turns else []
    needed = conversation_tokens(system_messages + history)
    if needed > prompt_budget:
        raise ContextOverflowError(needed, prompt_budget)
    for older_turn in reversed(turns[:-1]):
        longer_history = older_turn + history
        if conversation_tokens(system_messages + longer_history) > prompt_budget:
            break
        history = longer_history
    return system_messages + history


def budget_report(original: list[dict], kept: list[dict], context_window: int, reply_budget: int) -> dict:
    prompt_tokens = conversation_tokens(kept)
    _, original_turns = split_turns(original)
    _, kept_turns = split_turns(kept)
    return {
        "prompt_tokens": prompt_tokens,
        "reply_budget": reply_budget,
        "free_tokens": context_window - reply_budget - prompt_tokens,
        "kept_messages": len(kept),
        "dropped_messages": len(original) - len(kept),
        "dropped_turns": len(original_turns) - len(kept_turns),
    }
