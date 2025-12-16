from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import httpx


class LLMMessage(Dict[str, Any]):
    """
    Minimal message structure for LLM calls.

    Mirrors the common OpenAI-style chat format:
    {\"role\": \"user\"|\"system\"|\"assistant\", \"content\": \"...\"}
    """


class LLMClient(ABC):
    """
    Abstract interface for an LLM client.

    In a production OI stack this is intended to be backed by the
    **Vercel AI SDK (v5+)**, typically via a small Node.js service.
    The Python Agent only depends on this interface, so the underlying
    implementation can be swapped without touching agent logic.
    """

    @abstractmethod
    async def chat(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Perform a chat-style completion.

        - `messages`: conversation history.
        - `tools`: optional tool/function call schemas for tool-augmented reasoning.
        Returns a dict that can contain either plain text output or a
        tool-call description, depending on the model configuration.
        """


class VercelAILLMClient(LLMClient):
    """
    Real LLM client backed by a small Node.js HTTP service that uses the
    **Vercel AI SDK v5** under the hood (see `ai-service` folder).

    Configuration (environment variables):
    - VERCEL_AI_URL: base URL of the Node service (default: http://localhost:8787/chat)

    The Node service is responsible for:
    - Talking to OpenAI (or any other provider) using the Vercel AI SDK.
    - Handling tool schemas and deciding whether to call a tool.
    - Returning a simple JSON payload that this client forwards to the Agent.
    """

    def __init__(self) -> None:
        self._url = os.getenv("VERCEL_AI_URL", "http://localhost:8787/chat")

    async def chat(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "messages": messages,
            "tools": tools or [],
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self._url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        # Basic validation / normalization.
        if not isinstance(data, dict):
            raise ValueError("Unexpected response from Vercel AI service.")

        if data.get("type") == "tool_call":
            # Ensure arguments is a dict.
            raw_args = data.get("arguments") or {}
            if isinstance(raw_args, str):
                try:
                    raw_args = json.loads(raw_args)
                except json.JSONDecodeError:
                    raw_args = {}
            return {
                "type": "tool_call",
                "tool_name": data.get("tool_name"),
                "arguments": raw_args,
            }

        return {
            "type": "message",
            "content": data.get("content", ""),
        }


class MockLLMClient(LLMClient):  # pragma: no cover
    """
    Deprecated stub kept only to avoid breaking imports.

    The runtime never uses this class: the service requires a real Vercel AI
    SDK-backed client via `VercelAILLMClient`. If you import this by mistake,
    it will raise at call time.
    """

    async def chat(  # type: ignore[override]
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        raise RuntimeError(
            "MockLLMClient is disabled. Configure the real Vercel AI service "
            "via OPENAI_API_KEY / VERCEL_AI_URL."
        )


