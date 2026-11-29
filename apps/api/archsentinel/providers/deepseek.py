from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from time import perf_counter
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class ProviderError(RuntimeError):
    def __init__(self, message: str, *, code: str, retryable: bool, status_code: int | None = None):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class ProviderUsage:
    input_tokens: int
    cached_input_tokens: int
    output_tokens: int
    total_tokens: int


@dataclass(frozen=True, slots=True)
class ProviderResult[T: BaseModel]:
    output: T
    usage: ProviderUsage
    latency_ms: int
    response_id: str | None
    resolved_model: str
    finish_reason: str


class DeepSeekProvider:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        timeout_seconds: float = 90.0,
        max_retries: int = 2,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("DeepSeek API key is required")
        self._api_key = api_key
        self._max_retries = max(0, max_retries)
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout_seconds),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def complete_json(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        max_output_tokens: int,
    ) -> ProviderResult[T]:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "reasoning_effort": "none",
            "response_format": {"type": "json_object"},
            "max_tokens": max_output_tokens,
            "temperature": 0,
            "stream": False,
        }
        last_error: ProviderError | None = None
        for attempt in range(self._max_retries + 1):
            started = perf_counter()
            try:
                response = await self._client.post("/chat/completions", json=payload)
                latency_ms = round((perf_counter() - started) * 1000)
                if response.status_code >= 400:
                    retryable = response.status_code in {408, 409, 425, 429} or response.status_code >= 500
                    error = self._error_from_response(response, retryable=retryable)
                    if retryable and attempt < self._max_retries:
                        last_error = error
                        await asyncio.sleep(min(8.0, 0.5 * (2**attempt)))
                        continue
                    raise error
                try:
                    return self._parse_response(response.json(), response_model, latency_ms)
                except ProviderError as exc:
                    if exc.retryable and attempt < self._max_retries:
                        last_error = exc
                        await asyncio.sleep(min(8.0, 0.5 * (2**attempt)))
                        continue
                    raise
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_error = ProviderError(
                    "DeepSeek request timed out or could not connect",
                    code="transport_error",
                    retryable=True,
                )
                if attempt >= self._max_retries:
                    raise last_error from exc
                await asyncio.sleep(min(8.0, 0.5 * (2**attempt)))
        raise last_error or ProviderError("DeepSeek request failed", code="unknown", retryable=False)

    @staticmethod
    def _error_from_response(response: httpx.Response, *, retryable: bool) -> ProviderError:
        message = f"DeepSeek API returned HTTP {response.status_code}"
        code = "api_error"
        try:
            body = response.json()
            error = body.get("error", {})
            code = str(error.get("code") or code)
            provider_message = error.get("message")
            if isinstance(provider_message, str) and provider_message:
                message = provider_message[:500]
        except (ValueError, AttributeError):
            pass
        return ProviderError(message, code=code, retryable=retryable, status_code=response.status_code)

    @staticmethod
    def _parse_response(data: dict[str, Any], response_model: type[T], latency_ms: int) -> ProviderResult[T]:
        try:
            choice = data["choices"][0]
            message = choice["message"]
            content = message.get("content")
            if not isinstance(content, str) or not content.strip():
                raise ProviderError("DeepSeek returned empty JSON content", code="empty_content", retryable=True)
            parsed = json.loads(content)
            output = response_model.model_validate(parsed)
            usage = data.get("usage") or {}
            details = usage.get("prompt_tokens_details") or {}
            cached = details.get("cached_tokens", usage.get("prompt_cache_hit_tokens", 0))
            provider_usage = ProviderUsage(
                input_tokens=int(usage.get("prompt_tokens", 0)),
                cached_input_tokens=int(cached or 0),
                output_tokens=int(usage.get("completion_tokens", 0)),
                total_tokens=int(usage.get("total_tokens", 0)),
            )
            return ProviderResult(
                output=output,
                usage=provider_usage,
                latency_ms=latency_ms,
                response_id=data.get("id"),
                resolved_model=str(data.get("model") or "unknown"),
                finish_reason=str(choice.get("finish_reason") or "unknown"),
            )
        except ProviderError:
            raise
        except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError) as exc:
            raise ProviderError(
                "DeepSeek response failed structured JSON validation",
                code="invalid_structured_response",
                retryable=False,
            ) from exc
