from dataclasses import dataclass
from typing import Protocol


class LLMServiceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class StructuredCompletionRequest:
    system: str
    user: str


class LLMClient(Protocol):
    async def complete_json(
        self,
        request: StructuredCompletionRequest,
    ) -> dict[str, object]: ...
