"""爱游 — Agent 基类。

复用现有 agent.py 的 normalize_messages，提供可继承的 Agent 基类。
子类只需定义 system_prompt、tools 和 tool_handlers。
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from collections.abc import Awaitable
from dataclasses import dataclass, field
from typing import Any, Callable

from anthropic import Anthropic, AsyncAnthropic
from dotenv import load_dotenv

load_dotenv(override=True)


def normalize_messages(messages: list[dict]) -> list[dict]:
    """将内部消息列表规范化为 API 可接受的格式。

    1. 剥离内部元数据字段（以 _ 开头）
    2. 确保 tool_use 有匹配的 tool_result（缺失则插入占位）
    3. 合并连续同角色消息（API 要求严格交替）
    """
    # Step 1: 剥离内部字段
    cleaned: list[dict] = []
    for msg in messages:
        clean: dict[str, Any] = {"role": msg["role"]}
        if isinstance(msg.get("content"), str):
            clean["content"] = msg["content"]
        elif isinstance(msg.get("content"), list):
            clean["content"] = [
                {k: v for k, v in block.items() if not k.startswith("_")}
                for block in msg["content"]
                if isinstance(block, dict)
            ]
        else:
            clean["content"] = msg.get("content", "")
        cleaned.append(clean)

    # Step 2: tool_result 配对补齐
    existing_results: set[str | None] = set()
    for msg in cleaned:
        if isinstance(msg.get("content"), list):
            for block in msg["content"]:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    existing_results.add(block.get("tool_use_id"))

    for msg in cleaned:
        if msg["role"] != "assistant" or not isinstance(msg.get("content"), list):
            continue
        for block in msg["content"]:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("id") not in existing_results:
                cleaned.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": "(cancelled)",
                    }],
                })

    # Step 3: 合并连续同角色消息
    if not cleaned:
        return cleaned
    merged = [cleaned[0]]
    for msg in cleaned[1:]:
        if msg["role"] == merged[-1]["role"]:
            prev = merged[-1]
            prev_c = prev["content"] if isinstance(prev["content"], list) else [{"type": "text", "text": str(prev["content"])}]
            curr_c = msg["content"] if isinstance(msg["content"], list) else [{"type": "text", "text": str(msg["content"])}]
            prev["content"] = prev_c + curr_c
        else:
            merged.append(msg)
    return merged


@dataclass
class ToolDef:
    """工具定义，用于生成 Anthropic tool schema。"""
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[..., str] = field(default=lambda: "(not implemented)")


class BaseAgent:
    """所有 Agent 的基类。

    子类需要设置:
        - system_prompt: str
        - tool_defs: list[ToolDef]
        - max_tokens: int = 8000
    """

    system_prompt: str = "你是一个有用的助手。"
    tool_defs: list[ToolDef] = []
    max_tokens: int = 8000

    def __init__(self) -> None:
        if os.getenv("ANTHROPIC_BASE_URL"):
            os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
        self.client = Anthropic(base_url=os.getenv("ANTHROPIC_BASE_URL"))
        self.async_client = AsyncAnthropic(base_url=os.getenv("ANTHROPIC_BASE_URL"))
        self.model = os.environ["MODEL_ID"]

    @staticmethod
    def _serialize_assistant_content(content_blocks: list[Any]) -> list[dict[str, Any]]:
        """将 SDK content blocks 转为可序列化 dict。"""
        assistant_content: list[dict[str, Any]] = []
        for block in content_blocks:
            if block.type == "text":
                assistant_content.append({"type": "text", "text": block.text})
            elif block.type == "tool_use":
                assistant_content.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })
        return assistant_content

    @staticmethod
    async def _emit(
        emit: Callable[[dict[str, Any]], Awaitable[None]] | None,
        event: dict[str, Any],
    ) -> None:
        if emit is not None:
            await emit(event)

    @property
    def _tools_schema(self) -> list[dict]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "input_schema": t.input_schema,
            }
            for t in self.tool_defs
        ]

    @property
    def _handlers(self) -> dict[str, Callable]:
        return {t.name: t.handler for t in self.tool_defs}

    def run(self, messages: list[dict]) -> list[dict]:
        """同步执行 Agent 循环，返回完整的消息列表。"""
        while True:
            response = self.client.messages.create(
                model=self.model,
                system=self.system_prompt,
                messages=normalize_messages(messages),
                tools=self._tools_schema,
                max_tokens=self.max_tokens,
            )

            # 将原始 block 转为可序列化 dict
            assistant_content = self._serialize_assistant_content(response.content)
            messages.append({"role": "assistant", "content": assistant_content})

            if response.stop_reason != "tool_use":
                return messages

            # 处理工具调用
            results: list[dict] = []
            for block in response.content:
                if block.type == "tool_use":
                    handler = self._handlers.get(block.name)
                    output = handler(**block.input) if handler else f"Unknown tool: {block.name}"
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    })
            messages.append({"role": "user", "content": results})

    async def run_stream(
        self,
        messages: list[dict],
        emit: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> list[dict]:
        """异步流式执行 Agent 循环。

        直接向 emit 回调发送 text_delta/tool_call/tool_result 事件，
        同时返回完整消息列表供持久化与后处理使用。
        """
        while True:
            async with self.async_client.messages.stream(
                model=self.model,
                system=self.system_prompt,
                messages=normalize_messages(messages),
                tools=self._tools_schema,
                max_tokens=self.max_tokens,
            ) as stream:
                async for event in stream:
                    if event.type == "text":
                        await self._emit(emit, {
                            "type": "text_delta",
                            "content": event.text,
                        })

                final_message = await stream.get_final_message()

            assistant_content = self._serialize_assistant_content(final_message.content)
            messages.append({"role": "assistant", "content": assistant_content})

            if final_message.stop_reason != "tool_use":
                return messages

            results: list[dict[str, Any]] = []
            for block in final_message.content:
                if block.type == "tool_use":
                    await self._emit(emit, {
                        "type": "tool_call",
                        "name": block.name,
                        "input": block.input,
                        "call_id": block.id,
                    })

                    handler = self._handlers.get(block.name)
                    output = (
                        await asyncio.to_thread(handler, **block.input)
                        if handler
                        else f"Unknown tool: {block.name}"
                    )

                    await self._emit(emit, {
                        "type": "tool_result",
                        "call_id": block.id,
                        "content": output,
                    })

                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    })

            messages.append({"role": "user", "content": results})
