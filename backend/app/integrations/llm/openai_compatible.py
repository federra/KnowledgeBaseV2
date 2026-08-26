import json
from typing import Any

import httpx

from app.core.ai_config import ResolvedAIConfig
from app.integrations.llm.base import LLMServiceError, StructuredCompletionRequest


class OpenAICompatibleClient:
    def __init__(
        self,
        config: ResolvedAIConfig,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.transport = transport

    async def complete_json(
        self,
        request: StructuredCompletionRequest,
    ) -> dict[str, object]:
        endpoint = f"{str(self.config.base_url).rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key.get_secret_value()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": request.system},
                {"role": "user", "content": request.user},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.config.timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(endpoint, headers=headers, json=payload)
                response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise LLMServiceError(
                f"模型服务请求失败，HTTP {error.response.status_code}"
            ) from error
        except httpx.HTTPError as error:
            raise LLMServiceError("无法连接模型服务") from error

        try:
            response_payload: dict[str, Any] = response.json()
            content = response_payload["choices"][0]["message"]["content"]
            parsed: object = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise LLMServiceError("模型服务未返回有效JSON对象") from error
        if not isinstance(parsed, dict):
            raise LLMServiceError("模型服务必须返回JSON对象")
        return parsed
