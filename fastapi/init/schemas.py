from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Kind = Literal["title", "body"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class CreatePrompt(BaseModel):
    """Required inputs for a new prompt."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    text: Text
    kind: Kind


class EditPrompt(BaseModel):
    """Only the fields the client wants to change."""

    model_config = ConfigDict(extra="forbid")

    title: Title = Field(default=None)
    text: Text = Field(default=None)
    kind: Kind = Field(default=None)

    @model_validator(mode="after")
    def require_a_change(self):
        if not self.model_fields_set:
            raise ValueError("Send at least one of title, text or kind")
        return self


class PublicPrompt(BaseModel):
    """Only fields visible in the API."""

    id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=50)
    text: str = Field(min_length=1, max_length=1000)
    kind: Kind
