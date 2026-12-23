from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from schemas import CreatePrompt, EditPrompt, Kind, PublicPrompt


def create_app(prompts: dict[int, dict]) -> FastAPI:
    """Each call creates an independent API. Keys are ids, values include the id."""
    app = FastAPI(title="Prompt library")
    new_ids = count(max(prompts, default=0) + 1)

    # Register the five routes here. Keep all changes in memory.
    @app.get("/v1/prompts/{id}", response_model=PublicPrompt)
    async def get_prompt(id: int):
        if id not in prompts:
            raise HTTPException(status_code=404, detail="Prompt not found")
        return prompts[id]

    @app.get("/v1/prompts", response_model=list[PublicPrompt])
    async def list_prompts(
        kind: Kind | None = None,
        limit: Annotated[int, Query(ge=1, le=20)] = 10,
    ):
        found = [p for p in prompts.values() if kind is None or p["kind"] == kind]
        newest_first = sorted(found, key=lambda p: p["id"], reverse=True)
        return newest_first[:limit]

    @app.post("/v1/prompts", response_model=PublicPrompt, status_code=201)
    async def create_prompt(data: CreatePrompt):
        prompt = {"id": next(new_ids), **data.model_dump()}
        prompts[prompt["id"]] = prompt
        return prompt

    @app.patch("/v1/prompts/{id}", response_model=PublicPrompt)
    async def edit_prompt(id: int, data: EditPrompt):
        if id not in prompts:
            raise HTTPException(status_code=404, detail="Prompt not found")
        prompts[id].update(data.model_dump(exclude_unset=True))
        return prompts[id]

    @app.delete("/v1/prompts/{id}", status_code=204)
    async def delete_prompt(id: int):
        if id not in prompts:
            raise HTTPException(status_code=404, detail="Prompt not found")
        del prompts[id]

    return app


app = create_app({})
