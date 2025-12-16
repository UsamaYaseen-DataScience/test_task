from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from .agent import Agent
from .llm_client import LLMClient, VercelAILLMClient
from .tools.base import ToolRegistry
from .tools.governance_note import GovernanceNoteTool, list_governance_notes
from .tools.math_tool import MathTool
from .tools.web_search import WebSearchTool


class RunTaskRequest(BaseModel):
    goal: str = Field(..., description="User goal / task in natural language.")
    context: Optional[str] = Field(None, description="Optional extra context.")
    tools: Optional[List[str]] = Field(
        None, description="Optional list of tool names allowed for this run."
    )


class RunTaskResponse(BaseModel):
    status: str
    output: Any
    trace: List[Dict[str, Any]]


app = FastAPI(title="Agent Execution Core")

tool_registry = ToolRegistry()
tool_registry.register(WebSearchTool())
tool_registry.register(MathTool())
tool_registry.register(GovernanceNoteTool())


def _build_llm_client() -> LLMClient:
    """
    Build the real Vercel AI-backed client.

    The service now *requires* a configured Vercel AI / OpenAI backend.
    """
    if not (os.getenv("VERCEL_AI_URL") or os.getenv("OPENAI_API_KEY")):
        raise RuntimeError(
            "Vercel AI backend not configured. "
            "Set OPENAI_API_KEY (and optionally VERCEL_AI_URL) in your environment."
        )

    # By default we call the local Node service which itself uses the
    # Vercel AI SDK and reads OPENAI_API_KEY.
    return VercelAILLMClient()


agent = Agent(llm_client=_build_llm_client(), tool_registry=tool_registry)


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    """Return empty response for favicon requests."""
    return Response(status_code=204)


@app.get("/", include_in_schema=False, response_class=HTMLResponse)
async def index() -> HTMLResponse:
    """
    Minimal HTML UI for manual testing of the agent.
    """
    html_content = """
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <title>Agent Execution Core – Test UI</title>
      <style>
        body { font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
               max-width: 800px; margin: 2rem auto; padding: 0 1rem; }
        textarea, input, select { width: 100%; box-sizing: border-box; margin-top: 0.25rem; }
        textarea { min-height: 120px; }
        pre { background: #111827; color: #e5e7eb; padding: 1rem; border-radius: 0.5rem;
              overflow: auto; font-size: 0.875rem; }
        button { margin-top: 1rem; padding: 0.5rem 1rem; border-radius: 0.375rem;
                 border: none; background: #2563eb; color: white; cursor: pointer; }
        button:disabled { opacity: 0.6; cursor: default; }
        label { font-weight: 600; margin-top: 1rem; display: block; }
      </style>
    </head>
    <body>
      <h1>Agent Execution Core – Test UI</h1>
      <p>Use this minimal form to send a goal to <code>/run-task</code> and inspect the JSON response.</p>

      <label for="goal">Goal</label>
      <textarea id="goal" placeholder="Describe what you want the agent to do..."></textarea>

      <label for="context">Context (optional)</label>
      <textarea id="context" placeholder="Any extra background information..."></textarea>

      <label for="tools">Tools (optional, comma-separated)</label>
      <input id="tools" type="text" placeholder="e.g. web_search, math, governance_note" />

      <button id="run-btn">Run Task</button>

      <h2>Response</h2>
      <pre id="output">{}</pre>

      <script>
        const btn = document.getElementById('run-btn');
        const output = document.getElementById('output');

        btn.onclick = async () => {
          const goal = document.getElementById('goal').value.trim();
          const context = document.getElementById('context').value.trim();
          const toolsRaw = document.getElementById('tools').value.trim();

          if (!goal) {
            alert('Goal is required');
            return;
          }

          const body = { goal };
          if (context) body.context = context;
          if (toolsRaw) {
            body.tools = toolsRaw.split(',').map(t => t.trim()).filter(Boolean);
          }

          btn.disabled = true;
          output.textContent = 'Running...';
          try {
            const res = await fetch('/run-task', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify(body),
            });
            const json = await res.json();
            output.textContent = JSON.stringify(json, null, 2);
          } catch (err) {
            output.textContent = 'Error: ' + err;
          } finally {
            btn.disabled = false;
          }
        };
      </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/run-task", response_model=RunTaskResponse)
async def run_task_endpoint(payload: RunTaskRequest) -> RunTaskResponse:
    """
    Execute a task with the agent and return structured result + trace.
    """
    if not payload.goal.strip():
        raise HTTPException(status_code=400, detail="Goal must be a non-empty string.")

    result = await agent.run_task(
        goal=payload.goal,
        context=payload.context,
        allowed_tools=payload.tools,
    )
    return RunTaskResponse(**result)


@app.get("/governance-notes/{proposal_id}", response_model=List[str])
async def get_governance_notes(proposal_id: str) -> List[str]:
    """
    Return all governance notes for a given proposal_id.
    """
    if not proposal_id.strip():
        raise HTTPException(
            status_code=400, detail="proposal_id must be a non-empty string."
        )
    return list_governance_notes(proposal_id)


