from typing import Protocol

from pydantic import BaseModel, Field


class EmbeddingInput(BaseModel):
    content_hash: str = Field(min_length=64, max_length=64)
    text: str


class EmbeddingResult(BaseModel):
    content_hash: str = Field(min_length=64, max_length=64)
    model: str
    values: list[float]


class EmbeddingGateway(Protocol):
    """Provider-neutral batch embedding boundary keyed by immutable content hashes."""

    async def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingResult]: ...
