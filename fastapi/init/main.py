from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ConfigDict, StringConstraints

from provider import ORIGIN, get_client, settings
from service import events, open_stream

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGIN],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)
router = APIRouter()


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


@app.exception_handler(RequestValidationError)
async def reject_invalid_message(request, error):
    return JSONResponse({"detail": "invalid_message"}, status_code=422)


@router.post("/api/chat")
async def chat(body: ChatRequest, client: AsyncOpenAI = Depends(get_client)):
    try:
        stream = await open_stream(client, settings.llm_model, body.message)
    except OpenAIError:
        return JSONResponse({"detail": "model_unavailable"}, status_code=502)
    return StreamingResponse(events(stream), media_type="text/event-stream")


app.include_router(router)
