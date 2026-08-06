from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest
from anthropic import BadRequestError

import services.llm_extraction_service as extraction_service
from models.extraction_schemas import TravelFactExtraction


def test_llm_extraction_uses_application_settings(monkeypatch) -> None:
    captured: dict = {}

    class FakeAsyncAnthropic:
        def __init__(self, **kwargs) -> None:
            captured.update(kwargs)

    monkeypatch.setattr(extraction_service, "AsyncAnthropic", FakeAsyncAnthropic)
    monkeypatch.setattr(extraction_service.settings, "MODEL_ID", "configured-model")
    monkeypatch.setattr(extraction_service.settings, "ANTHROPIC_API_KEY", "configured-key")
    monkeypatch.setattr(extraction_service.settings, "ANTHROPIC_BASE_URL", "https://example.test")

    service = extraction_service.LLMExtractionService()

    assert service.model == "configured-model"
    assert captured == {
        "api_key": "configured-key",
        "base_url": "https://example.test",
    }


@pytest.mark.asyncio
async def test_extraction_retries_without_forced_tool_choice() -> None:
    calls: list[dict] = []
    request = httpx.Request("POST", "https://example.test/messages")
    response = httpx.Response(400, request=request)

    class FakeMessages:
        async def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                raise BadRequestError(
                    "Thinking mode does not support this tool_choice",
                    response=response,
                    body={"error": {"message": "Thinking mode does not support this tool_choice"}},
                )
            return SimpleNamespace(content=[SimpleNamespace(
                type="tool_use",
                input={"destination": "平潭", "confidence": 0.9},
            )])

    service = object.__new__(extraction_service.LLMExtractionService)
    service.model = "thinking-model"
    service.async_client = SimpleNamespace(messages=FakeMessages())

    result = await service.aextract("平潭适合海岛旅行")

    assert isinstance(result, TravelFactExtraction)
    assert result.destination == "平潭"
    assert "tool_choice" in calls[0]
    assert "tool_choice" not in calls[1]
