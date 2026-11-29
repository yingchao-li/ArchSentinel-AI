import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel

from archsentinel.providers.deepseek import DeepSeekProvider, ProviderError


class Output(BaseModel):
    answer: str


def response_payload(content: str = '{"answer":"ok"}') -> dict:
    return {
        "id": "chat-test",
        "model": "deepseek-flash",
        "choices": [{"finish_reason": "stop", "message": {"content": content, "reasoning_content": "discard"}}],
        "usage": {
            "prompt_tokens": 20,
            "completion_tokens": 5,
            "total_tokens": 25,
            "prompt_tokens_details": {"cached_tokens": 7},
        },
    }


def provider_for(handler) -> DeepSeekProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.deepseek.com")
    return DeepSeekProvider(api_key="test-key", client=client, max_retries=0)


def test_deepseek_parses_structured_output_and_usage() -> None:
    async def run() -> None:
        provider = provider_for(lambda _: httpx.Response(200, json=response_payload()))
        result = await provider.complete_json(
            model="deepseek-flash",
            system_prompt="Return JSON",
            user_prompt="test",
            response_model=Output,
            max_output_tokens=100,
        )
        assert result.output.answer == "ok"
        assert result.usage.input_tokens == 20
        assert result.usage.cached_input_tokens == 7
        assert not hasattr(result.output, "reasoning_content")
        await provider._client.aclose()

    asyncio.run(run())


@pytest.mark.parametrize("content", ["", "   ", "not-json", json.dumps({"wrong": "shape"})])
def test_deepseek_rejects_empty_or_malformed_json(content: str) -> None:
    async def run() -> None:
        provider = provider_for(lambda _: httpx.Response(200, json=response_payload(content)))
        with pytest.raises(ProviderError):
            await provider.complete_json(
                model="deepseek-flash",
                system_prompt="Return JSON",
                user_prompt="test",
                response_model=Output,
                max_output_tokens=100,
            )
        await provider._client.aclose()

    asyncio.run(run())


def test_deepseek_reports_timeout_and_rate_limit() -> None:
    async def timeout_run() -> None:
        def timeout_handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("slow", request=request)

        provider = provider_for(timeout_handler)
        with pytest.raises(ProviderError, match="timed out") as captured:
            await provider.complete_json(
                model="deepseek-flash",
                system_prompt="Return JSON",
                user_prompt="test",
                response_model=Output,
                max_output_tokens=100,
            )
        assert captured.value.retryable is True
        await provider._client.aclose()

    async def rate_limit_run() -> None:
        provider = provider_for(
            lambda _: httpx.Response(429, json={"error": {"code": "rate_limit", "message": "Too many requests"}})
        )
        with pytest.raises(ProviderError, match="Too many requests") as captured:
            await provider.complete_json(
                model="deepseek-flash",
                system_prompt="Return JSON",
                user_prompt="test",
                response_model=Output,
                max_output_tokens=100,
            )
        assert captured.value.code == "rate_limit"
        assert captured.value.retryable is True
        await provider._client.aclose()

    asyncio.run(timeout_run())
    asyncio.run(rate_limit_run())
