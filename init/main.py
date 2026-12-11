"""A tiny terminal chat with the product assistant. An empty line quits.

Copy .env.example to .env, fill in your provider, then run from this folder:

    python main.py
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

from assistant import ProductAssistant, load_product

HERE = Path(__file__).resolve().parent


def main() -> None:
    load_dotenv(HERE / ".env")
    bot = ProductAssistant(load_product(HERE / "product.json"))
    print("Ask about the product. An empty line quits.")
    while True:
        question = input("> ").strip()
        if not question:
            break
        reply = bot.ask(question)
        print(reply.text + (" [truncated]" if reply.truncated else ""))
        print(f"(this answer: {reply.cost} toman, total: {bot.total_cost} toman)")


if __name__ == "__main__":
    main()
