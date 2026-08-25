from collections.abc import Mapping
from typing import Any, Protocol


class ModelAdapter(Protocol):
    async def parse(
        self,
        source_uri: str,
        output_schema: Mapping[str, Any],
    ) -> Mapping[str, Any]: ...
