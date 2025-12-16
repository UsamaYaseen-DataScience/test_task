from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    """
    Base interface for all tools the Agent can call.
    """

    name: str
    description: str
    input_schema: Dict[str, Any]

    @abstractmethod
    async def run(self, **kwargs: Any) -> Any:
        """
        Execute the tool with validated keyword arguments.
        Implementations should perform input validation and raise
        ValueError for invalid inputs.
        """


class ToolRegistry:
    """
    Simple in-memory registry to look up tools by name.
    """

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    def definitions(self) -> Dict[str, Dict[str, Any]]:
        """
        Return a machine-readable map of tool definitions
        (name -> {description, input_schema}).
        """
        return {
            name: {
                "description": tool.description,
                "input_schema": tool.input_schema,
            }
            for name, tool in self._tools.items()
        }


