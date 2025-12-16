from __future__ import annotations

from typing import Any, Dict, List

from .base import Tool


class WebSearchTool(Tool):
    """
    Mock or real web search tool.

    For this exercise we keep it mocked, but the interface is ready to plug
    into a real search backend later.
    """

    name = "web_search"
    description = "Search the web and return a list of result summaries."
    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query text"}
        },
        "required": ["query"],
    }

    async def run(self, **kwargs: Any) -> List[Dict[str, Any]]:
        query = kwargs.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("`query` must be a non-empty string.")

        # Mocked search results.
        return [
            {"title": "Result 1", "url": "https://example.com/1", "snippet": f"Summary for '{query}' #1."},
            {"title": "Result 2", "url": "https://example.com/2", "snippet": f"Summary for '{query}' #2."},
        ]


