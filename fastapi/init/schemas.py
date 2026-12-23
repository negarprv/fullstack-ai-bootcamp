from pydantic import BaseModel


class CreatePrompt(BaseModel):
    """Required inputs for a new prompt."""


class EditPrompt(BaseModel):
    """Only the fields the client wants to change."""


class PublicPrompt(BaseModel):
    """Only fields visible in the API."""
