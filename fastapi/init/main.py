from fastapi import FastAPI

from schemas import CreatePrompt, EditPrompt, PublicPrompt


def create_app(prompts: dict[int, dict]) -> FastAPI:
    """Each call creates an independent API. Keys are ids, values include the id."""
    app = FastAPI(title="Prompt library")

    # Register the five routes here. Keep all changes in memory.
    return app


app = create_app({})
