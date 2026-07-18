from typing import Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from repointel_api.domain.project_model import ModelUsage

StructuredOutput = TypeVar("StructuredOutput", bound=BaseModel)


class StructuredModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    system_instruction: str
    prompt: str
    model: str
    maximum_output_tokens: int = Field(ge=1)
    temperature: float = Field(default=0.1, ge=0, le=2)


class StructuredModelResponse[StructuredOutputT: BaseModel](BaseModel):
    output: StructuredOutputT
    usage: ModelUsage


class StructuredModelGateway(Protocol):
    async def generate(
        self,
        request: StructuredModelRequest,
        response_type: type[StructuredOutput],
    ) -> StructuredModelResponse[StructuredOutput]: ...
