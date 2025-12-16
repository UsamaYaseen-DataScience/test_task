from __future__ import annotations

from typing import Any, Dict, List, Optional

from .llm_client import LLMClient
from .tools.base import ToolRegistry


class Agent:
    """
    Minimal agent that uses an LLM to decide whether to call tools
    or answer directly, and maintains an execution trace.

    Supports simple multi-step behaviour: the LLM can request multiple
    tool calls in sequence, with the Agent feeding back tool results as
    additional context until the model returns a final answer or a
    maximum step budget is reached.
    """

    def __init__(
        self,
        llm_client: LLMClient,
        tool_registry: Optional[ToolRegistry] = None,
        max_steps: int = 5,
    ) -> None:
        self.llm_client = llm_client
        self.tool_registry = tool_registry or ToolRegistry()
        self.max_steps = max_steps

    async def run_task(
        self,
        goal: str,
        context: Optional[str] = None,
        allowed_tools: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Execute a task given a goal, optional context, and optional subset of tools.

        Returns a structured result:
        {
          "status": "success" | "error",
          "output": ...,
          "trace": [...step objects...]
        }
        """
        trace: List[Dict[str, Any]] = []

        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are an agent that can use tools or answer directly. "
                    "When you request a tool call, the external system will "
                    "execute it and feed you back a natural-language summary "
                    "of the result as additional context. Use as many tools "
                    "as needed, then provide a clear final answer."
                ),
            },
            {
                "role": "user",
                "content": goal,
            },
        ]
        if context:
            messages.append({"role": "user", "content": f"Context: {context}"})

        all_defs = self.tool_registry.definitions()
        if allowed_tools is not None:
            tool_defs = {name: all_defs[name] for name in allowed_tools if name in all_defs}
        else:
            tool_defs = all_defs

        tool_schemas = [
            {
                "name": name,
                "description": meta["description"],
                "input_schema": meta["input_schema"],
            }
            for name, meta in tool_defs.items()
        ]

        last_output: Any = None

        for step_index in range(self.max_steps):
            try:
                llm_decision = await self.llm_client.chat(messages=messages, tools=tool_schemas)
            except Exception as exc:  # noqa: BLE001
                trace.append(
                    {
                        "type": "llm_error",
                        "step": step_index,
                        "error": str(exc),
                    }
                )
                return {"status": "error", "output": None, "trace": trace}

            trace.append(
                {
                    "type": "llm_decision",
                    "step": step_index,
                    "raw": llm_decision,
                }
            )

            if llm_decision.get("type") == "tool_call":
                tool_name = llm_decision.get("tool_name")
                arguments = llm_decision.get("arguments", {})
                
                # Validate tool_name
                if not tool_name or not isinstance(tool_name, str):
                    trace.append(
                        {
                            "type": "tool_error",
                            "step": step_index,
                            "tool": tool_name,
                            "error": f"Invalid tool_name: {tool_name}",
                        }
                    )
                    return {"status": "error", "output": None, "trace": trace}
                
                # Validate arguments
                if not isinstance(arguments, dict):
                    trace.append(
                        {
                            "type": "tool_error",
                            "step": step_index,
                            "tool": tool_name,
                            "error": f"Invalid arguments type: expected dict, got {type(arguments)}",
                        }
                    )
                    return {"status": "error", "output": None, "trace": trace}
                
                try:
                    tool = self.tool_registry.get(tool_name)
                except KeyError as exc:
                    trace.append(
                        {
                            "type": "tool_error",
                            "step": step_index,
                            "tool": tool_name,
                            "error": str(exc),
                        }
                    )
                    return {"status": "error", "output": None, "trace": trace}

                try:
                    result = await tool.run(**arguments)
                except Exception as exc:  # noqa: BLE001
                    trace.append(
                        {
                            "type": "tool_error",
                            "step": step_index,
                            "tool": tool_name,
                            "arguments": arguments,
                            "error": str(exc),
                        }
                    )
                    return {"status": "error", "output": None, "trace": trace}

                step_record = {
                    "type": "tool_result",
                    "step": step_index,
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result,
                }
                trace.append(step_record)
                last_output = result

                # Feed a natural-language summary of the tool result back into the conversation
                # so the LLM can decide whether to call further tools or finalize.
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Tool '{tool_name}' executed with arguments {arguments} "
                            f"and produced result: {result}"
                        ),
                    }
                )
                continue

            # Default: treat as direct answer and stop.
            content = llm_decision.get("content", "")
            if not isinstance(content, str):
                # Handle case where content might be None or other type
                content = str(content) if content is not None else ""
            
            trace.append(
                {
                    "type": "message",
                    "step": step_index,
                    "content": content,
                }
            )
            last_output = content
            return {"status": "success", "output": last_output, "trace": trace}

        # Max steps reached without a final message.
        trace.append(
            {
                "type": "max_steps_reached",
                "max_steps": self.max_steps,
            }
        )
        return {"status": "success", "output": last_output, "trace": trace}



