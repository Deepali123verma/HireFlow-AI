from typing import Literal

from pydantic import BaseModel, Field


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "model"]
    content: str = Field(min_length=1, max_length=10000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    history: list[ChatHistoryMessage] = Field(default_factory=list, max_length=50)


class ChatResponse(BaseModel):
    response: str
    answer: str
    sources: list[str] = Field(default_factory=list)
    data: dict | list | None = None
    document_sources: list[dict] = Field(default_factory=list)
    pending_action: dict | None = None
