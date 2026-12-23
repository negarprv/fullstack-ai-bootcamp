from fastapi import APIRouter, Depends, FastAPI
from openai import AsyncOpenAI

from provider import get_client, settings
from service import open_stream

app = FastAPI()
router = APIRouter()


@router.post("/api/chat")
async def chat(body: dict, client: AsyncOpenAI = Depends(get_client)):
    # Bug: no validation, CORS, streaming or error handling yet.
    answer = await open_stream(client, settings.llm_model, body["message"])
    return {"text": answer.choices[0].message.content}


app.include_router(router)
