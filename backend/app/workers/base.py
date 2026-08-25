from collections.abc import Mapping
from typing import Any, Protocol


class JobHandler(Protocol):
    async def handle(self, payload: Mapping[str, Any]) -> None: ...
