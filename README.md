## Agent Execution Core – Python Service

### Overview

This service implements the test task for the **Python Engineer – LLM Team** role:
an LLM-powered **Agent Execution Core** that can run tools, track state, and expose
an HTTP API suitable for orchestration by an AI CEO layer inside the OI ecosystem.

The implementation focuses on:
- **Clean, modular Python architecture**.
- **Tool-oriented agent design** with clear traces.
- A **real LLM backend** wired through a small Node.js service that uses the
  **Vercel AI SDK v5** ([docs](https://ai-sdk.dev/docs/getting-started)), keeping
  the Python side backend-agnostic.

---

## Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         HTTP Client                             │
│                    (Browser, curl, API)                         │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            │ HTTP (REST)
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                    FastAPI Application                          │
│                      (app/api.py)                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  POST /run-task                                           │  │
│  │  GET /governance-notes/{proposal_id}                      │  │
│  │  GET / (Web UI)                                           │  │
│  └──────────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            │ Agent.run_task()
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                      Agent Core                                 │
│                    (app/agent.py)                               │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  • Maintains execution trace                              │  │
│  │  • Multi-step loop (max_steps)                            │  │
│  │  • Tool selection & sequencing                             │  │
│  └──────────────────────────────────────────────────────────┘  │
└───────────────┬───────────────────────────┬───────────────────┘
                │                             │
                │ LLM Decision                │ Tool Execution
                │                             │
┌───────────────▼───────────────┐  ┌─────────▼───────────────────┐
│      LLM Client               │  │    Tool Registry             │
│   (app/llm_client.py)        │  │   (app/tools/base.py)       │
│                              │  │                              │
│  ┌────────────────────────┐  │  │  ┌──────────────────────┐   │
│  │ LLMClient (abstract)   │  │  │  │ • WebSearchTool      │   │
│  │   └─ VercelAILLMClient │  │  │  │ • MathTool           │   │
│  └────────────────────────┘  │  │  │ • GovernanceNoteTool │   │
└───────────────┬───────────────┘  │  └──────────────────────┘   │
                │                  └──────────────────────────────┘
                │ HTTP POST
                │
┌───────────────▼─────────────────────────────────────────────────┐
│            Node.js Vercel AI Service                            │
│              (ai-service/server.mjs)                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Uses Vercel AI SDK v5                                   │  │
│  │  • generateText() with tools                              │  │
│  │  • Tool schema conversion (JSON Schema → Zod)            │  │
│  └──────────────────────────────────────────────────────────┘  │
└───────────────┬─────────────────────────────────────────────────┘
                │
                │ OpenAI API
                │
┌───────────────▼─────────────────────────────────────────────────┐
│                    OpenAI (or other LLM)                       │
│              (gpt-4o-mini, gpt-4, etc.)                        │
└─────────────────────────────────────────────────────────────────┘
```

### Modules

- `app/agent.py`
  - Contains the `Agent` class which:
    - Accepts `goal`, optional `context`, and an optional list of allowed tools.
    - Calls an `LLMClient` to decide **tool call vs. direct answer**.
    - Executes tools via a `ToolRegistry`.
    - Returns a structured result: `{ status, output, trace }`.

- `app/llm_client.py`
  - `LLMClient`: abstract interface for LLM access.
  - `VercelAILLMClient`: implementation that calls the local Node.js
    service in `ai-service/`, which itself uses the **Vercel AI SDK v5**
    (`ai` + `@ai-sdk/openai`) to talk to OpenAI (or other providers).
    - Reads `VERCEL_AI_URL` (optional) and defaults to `http://localhost:8787/chat`.

- `app/tools/base.py`
  - `Tool`: abstract base class for tools.
  - `ToolRegistry`: simple in-memory registry mapping tool names to instances
    and exposing their schemas.

- `app/tools/web_search.py`
  - `WebSearchTool`: mocked web search that returns a list of result summaries
    for a given `query` string.

- `app/tools/math_tool.py`
  - `MathTool`: safely evaluates arithmetic expressions using the Python AST,
    with strict validation and error handling.

- `app/tools/governance_note.py`
  - `GovernanceNoteTool`: appends governance notes to an in-memory store keyed
    by `proposal_id`.
  - `list_governance_notes(proposal_id)`: helper to fetch notes for the API.

- `app/api.py`
  - FastAPI application exposing:
    - `POST /run-task`: run an agent task and return `{ status, output, trace }`.
    - `GET /governance-notes/{proposal_id}`: return all notes for a proposal.
  - Wires together:
    - `ToolRegistry` with three tools.
    - `LLMClient` built via `_build_llm_client()`:
      - Uses `VercelAILLMClient` when the Vercel AI Node service / `OPENAI_API_KEY`
        is configured.
      - Falls back to `MockLLMClient` when nothing is configured.

- `main.py`
  - Provides a `main()` function that runs the FastAPI app with `uvicorn`.
  - This entrypoint can also be imported by orchestration frameworks like
    Trigger.dev for scheduled/reliable execution.

- `ai-service/`
  - Small Node.js HTTP service that uses the **Vercel AI SDK v5**:
    - `package.json`: defines dependencies (`ai`, `@ai-sdk/openai`, `dotenv`).
    - `server.mjs`: exposes `POST /chat` which:
      - Accepts `{ messages, tools }` from the Python Agent.
      - Uses `generateText()` with tool definitions to let the model decide
        whether to call a tool.
      - Returns either `{ type: "message", content }` or
        `{ type: "tool_call", tool_name, arguments }`.
      - Includes usage tracking and finish reason for observability.

#### Why `generateText` instead of `createAgent` or `streamText`?

**`createAgent` is not available in Vercel AI SDK v5**

Initially, we attempted to use `createAgent`, but it's not exported by the `ai` package in version 5. The error encountered was:
```
SyntaxError: The requested module 'ai' does not provide an export named 'createAgent'
```

**Why `generateText` is the correct choice:**

The service uses **`generateText`** from Vercel AI SDK v5, which is the optimal choice for agent-based workflows:

- **Complete responses**: Agent loops require full LLM responses before proceeding to the next step
- **Tool calls**: Tool execution needs complete tool call data, not streaming chunks
- **Multi-step workflows**: The agent chains multiple tool calls and LLM decisions, requiring complete results at each step
- **Simpler error handling**: Synchronous error handling is easier than stream error management

**When to use `streamText` instead:**
- Real-time chat UIs where tokens should appear as they're generated
- Interactive applications requiring immediate user feedback
- Streaming responses directly to browser clients

**Why not `createAgent`?**
- `createAgent` is **not available** in Vercel AI SDK v5 (the version required by the task)
- We implement agent logic in Python (`app/agent.py`) which orchestrates multiple `generateText` calls
- This gives us full control over the agent loop, error handling, and trace generation
- The Python Agent class handles multi-step workflows by chaining `generateText` calls with tool results

**Architecture Decision:**
- **Node.js service**: Uses `generateText` for LLM communication (single-step decisions)
- **Python Agent**: Implements the agent loop (multi-step orchestration)
- This separation keeps the LLM abstraction clean while giving us full control over agent behavior

For this agent execution core, `generateText` provides the best balance of functionality, simplicity, and reliability for multi-step agent workflows.

---

## Running the Service Locally

### 1. Install Python dependencies (local dev)

```bash
pip install -r requirements.txt
```

### 2. Install Node / Vercel AI SDK dependencies (local dev)

```bash
cd ai-service
npm install
cd ..
```

### 3. Configure environment variables

**Create a `.env.example` file** (for reference) and a `.env` file (for actual use) in the project root:

**`.env.example`** (commit this to the repository):
```bash
OPENAI_API_KEY=sk-your-openai-key-here
# Optional: override default model (defaults to gpt-4o-mini)
OPENAI_MODEL=gpt-4o-mini
# Optional: override the Node service URL (defaults to http://localhost:8787/chat)
VERCEL_AI_URL=http://localhost:8787/chat
```

**`.env`** (do NOT commit this - it contains your real API key):
```bash
OPENAI_API_KEY=sk-your-actual-openai-key-here
# Optional: override default model (defaults to gpt-4o-mini)
# OPENAI_MODEL=gpt-4o-mini
#
# Optional: override the Node service URL (defaults to http://localhost:8787/chat)
# VERCEL_AI_URL=http://localhost:8787/chat
```

On Windows PowerShell, you can alternatively set it for the session:

```powershell
$env:OPENAI_API_KEY="sk-your-openai-key-here"
```

### 4. Run the Vercel AI Node service (local dev)

In one terminal:

```bash
cd ai-service
npm start
```

This will start the Node.js HTTP server on `http://localhost:8787/chat`, using
the **Vercel AI SDK v5** ([docs](https://ai-sdk.dev/docs/getting-started)).

### 5. Run the Python API server (local dev)
Bash:

```bash
python main.py
```

The service will start on `http://localhost:8000`.

### 6. Access the Web UI

Once the service is running (either locally or via Docker), you can access a simple HTML UI for testing:

**Open your browser and navigate to:**
```
http://localhost:8000/
```

The UI provides:
- A form to enter your **goal** (required)
- Optional **context** field
- Optional **tools** field (comma-separated tool names)
- A **Run Task** button to execute the agent
- A **Response** area showing the JSON result with full trace

This makes it easy to test the agent without using `curl` commands.

### 7. Run everything with Docker (preferred for demo)

You can also run the full stack with a single command using `docker-compose.yml`.

From the project root (where `docker-compose.yml` is located):

```bash
docker compose up --build
```

This will:
- Build and start the **Vercel AI service** container (`vercel-ai`) on port `8787`.
- Build and start the **Python API** container (`api`) on port `8000`.

Make sure your `.env` (with `OPENAI_API_KEY=...`) is present in the project root
before running `docker compose up` so the containers receive the key.

**After starting with Docker, access the Web UI at:**
```
http://localhost:8000/
```

---

## HTTP API

### POST `/run-task`

Execute an agent task with a natural language goal.

- **Endpoint**: `POST /run-task`
- **Content-Type**: `application/json`

#### Request Body

```json
{
  "goal": "string (required)",
  "context": "optional string",
  "tools": ["optional", "list", "of", "tool_names"]
}
```

**Fields**:
- `goal` (required): Natural language description of what the agent should do
- `context` (optional): Additional background information
- `tools` (optional): List of tool names to restrict the agent to (e.g., `["math", "web_search"]`)

#### Success Response (200 OK)

```json
{
  "status": "success",
  "output": {
    "content": "The result is 7."
  },
  "trace": [
    {
      "type": "llm_decision",
      "step": 0,
      "raw": {
        "type": "tool_call",
        "tool_name": "math",
        "arguments": { "expression": "1 + 2 * 3" }
      }
    },
    {
      "type": "tool_result",
      "step": 0,
      "tool": "math",
      "arguments": { "expression": "1 + 2 * 3" },
      "result": {
        "expression": "1 + 2 * 3",
        "value": 7
      }
    },
    {
      "type": "llm_decision",
      "step": 1,
      "raw": {
        "type": "message",
        "content": "The result is 7."
      }
    }
  ]
}
```

#### Error Responses

**400 Bad Request** - Invalid input:
```json
{
  "detail": "goal field is required"
}
```

**500 Internal Server Error** - LLM service unavailable:
```json
{
  "status": "error",
  "output": null,
  "trace": [
    {
      "type": "llm_error",
      "step": 0,
      "error": "Connection to Vercel AI service failed"
    }
  ]
}
```

**500 Internal Server Error** - Tool execution failed:
```json
{
  "status": "error",
  "output": null,
  "trace": [
    {
      "type": "llm_decision",
      "step": 0,
      "raw": { "type": "tool_call", "tool_name": "math", "arguments": {} }
    },
    {
      "type": "tool_error",
      "step": 0,
      "tool": "math",
      "arguments": {},
      "error": "`expression` must be a non-empty string."
    }
  ]
}
```

#### Example cURL Request

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Calculate 1 + 2 * 3",
    "context": "Solve this arithmetic expression",
    "tools": ["math"]
  }'
```

---

### GET `/governance-notes/{proposal_id}`

Retrieve all governance notes for a specific proposal.

- **Endpoint**: `GET /governance-notes/{proposal_id}`
- **Path Parameter**: `proposal_id` (string) - The ID of the proposal

#### Success Response (200 OK)

```json
[
  "This proposal looks good and aligns with our goals.",
  "Consider adding more details about implementation timeline."
]
```

**Empty Response** (no notes found):
```json
[]
```

#### Example cURL Request

```bash
curl http://localhost:8000/governance-notes/PROPOSAL-001
```

---

### GET `/` (Web UI)

Simple HTML interface for testing the agent interactively.

- **Endpoint**: `GET /`
- **Response**: HTML page with form to submit tasks

Access at: `http://localhost:8000/`

---

### GET `/docs` (API Documentation)

Interactive API documentation generated by FastAPI (Swagger UI).

- **Endpoint**: `GET /docs`
- **Response**: Interactive API documentation

Access at: `http://localhost:8000/docs`

---

## Example Tasks

### 1. Single-tool usage (MathTool)

```bash
curl -X POST http://localhost:8000/run-task ^
  -H "Content-Type: application/json" ^
  -d "{\"goal\": \"Calculate a simple arithmetic expression: 1 + 2 * 3.\"}"
```

The LLM should decide to call the `math` tool and return the evaluated result.

### 2. Single-tool usage (WebSearchTool)

```bash
curl -X POST http://localhost:8000/run-task ^
  -H "Content-Type: application/json" ^
  -d "{\"goal\": \"Search the web for latest information about sovereign AI.\"}"
```

The LLM should choose the `web_search` tool and you will see mocked summaries.

### 3. GovernanceNoteTool usage

Add a note:

```bash
curl -X POST http://localhost:8000/run-task ^
  -H "Content-Type: application/json" ^
  -d "{\"goal\": \"Add a governance note about proposal ABC increasing rewards.\"}"
```

Then read notes:

```bash
curl http://localhost:8000/governance-notes/ABC
```

You should see the stored note(s) for `proposal_id = "ABC"`.

### 4. Explicit tool selection

You can limit which tools the agent is allowed to use in a run:

```bash
curl -X POST http://localhost:8000/run-task ^
  -H "Content-Type: application/json" ^
  -d "{\"goal\": \"Please do a web search about Trigger.dev.\", \"tools\": [\"web_search\"]}"
```

### 5. Multi-step, multi-tool usage

Because the Agent can loop over multiple LLM decisions, you can ask it to
combine tools in a single run, for example:

```bash
curl -X POST http://localhost:8000/run-task ^
  -H "Content-Type: application/json" ^
  -d "{\"goal\": \"Search for information about sovereign AI, then perform a small calculation and add a governance note to proposal ABC summarizing the findings.\"}"
```

The exact behaviour depends on the model, but the trace will show any sequence
of tool calls (e.g., `web_search` → `math` → `governance_note`) followed by a
final message once the LLM is satisfied.

---

## Troubleshooting

### Common Issues

#### 1. "Vercel AI backend not configured" Error

**Problem**: The Python service can't connect to the Node.js Vercel AI service.

**Solutions**:
- **If running locally**: Make sure the Node.js service is running on port `8787`
  ```bash
  cd ai-service
  npm start
  ```
- **If running in Docker**: Check that both containers are running
  ```bash
  docker compose ps
  ```
- **Check environment variables**: Ensure `OPENAI_API_KEY` is set in your `.env` file
- **Verify VERCEL_AI_URL**: 
  - Local: `http://localhost:8787/chat`
  - Docker: `http://vercel-ai:8787/chat` (set automatically in docker-compose.yml)

#### 2. "Connection refused" or Network Errors

**Problem**: The Python API can't reach the Vercel AI service.

**Solutions**:
- Check if the Node.js service is listening:
  ```bash
  # Local
  curl http://localhost:8787/health
  
  # Docker
  docker compose exec vercel-ai curl http://localhost:8787/health
  ```
- Verify port mappings in `docker-compose.yml`
- Check firewall settings

#### 3. Tool Execution Errors

**Problem**: Tools fail with validation errors.

**Common causes**:
- **MathTool**: Invalid expression syntax
  ```json
  // ❌ Bad
  { "expression": "" }
  
  // ✅ Good
  { "expression": "1 + 2 * 3" }
  ```
- **WebSearchTool**: Missing query parameter
- **GovernanceNoteTool**: Missing `proposal_id` or `note`

**Solution**: Check the trace in the error response to see which tool failed and why.

#### 4. LLM Returns Empty Tool Calls

**Problem**: The LLM decides to call a tool but provides empty arguments.

**Solutions**:
- Check the trace to see what the LLM returned
- Try being more explicit in your goal:
  ```json
  {
    "goal": "Use the math tool to calculate 2 + 2",
    "tools": ["math"]
  }
  ```
- Verify the tool schemas are being sent correctly to the LLM

#### 5. Docker Build Failures

**Problem**: `npm install` fails in the Node.js container.

**Solutions**:
- Check network connectivity
- Try rebuilding without cache:
  ```bash
  docker compose build --no-cache vercel-ai
  ```
- Verify Node.js version compatibility (uses Node 22)

#### 6. Web UI Not Loading

**Problem**: Browser shows 404 or blank page.

**Solutions**:
- Verify the API service is running: `curl http://localhost:8000/`
- Check browser console (F12) for JavaScript errors
- Try hard refresh: `Ctrl + Shift + R` (or `Ctrl + F5`)
- Verify you're accessing `http://localhost:8000/` (not `/run-task`)

### Debugging Tips

1. **Check Logs**:
   ```bash
   # Docker logs
   docker compose logs api
   docker compose logs vercel-ai
   
   # Follow logs in real-time
   docker compose logs -f api vercel-ai
   ```

2. **Test Individual Components**:
   ```bash
   # Test Node.js service health
   curl http://localhost:8787/health
   
   # Test Python API
   curl http://localhost:8000/docs
   
   # Test agent endpoint
   curl -X POST http://localhost:8000/run-task \
     -H "Content-Type: application/json" \
     -d '{"goal": "test"}'
   ```

3. **Verify Environment Variables**:
   ```bash
   # In Docker
   docker compose exec api env | grep OPENAI
   docker compose exec api env | grep VERCEL
   ```

4. **Check Trace Output**: The trace in error responses shows exactly where the execution failed, making debugging easier.

---

## Notes on Trigger.dev / Orchestration

- The `Agent` class in `app/agent.py` exposes a clean async method:
  - `run_task(goal: str, context: Optional[str], allowed_tools: Optional[List[str]])`
  - This method is a natural entrypoint for **Trigger.dev** jobs.
- Orchestration code can:
  - Import `Agent` and the configured `LLMClient` and `ToolRegistry`.
  - Schedule periodic or event-driven calls to `run_task`.
  - Use the returned `trace` for monitoring, governance, and auditing.

---

## Extensibility Toward Decentralized Infra

To extend this core into the OI ecosystem:

- **On-chain tools**
  - Add new `Tool` implementations that interact with blockchain RPC endpoints
    or smart contracts (e.g., `OnChainProposalTool`, `TokenTransferTool`,
    `TreasuryTool`).
  - Expose their schemas via `ToolRegistry` so the LLM can discover and
    reason about them alongside the existing tools.
  - The Agent core and HTTP API do **not** need to change: only new tools
    are added, which keeps decentralized infra concerns isolated in one
    layer of the system.

- **AI-led organization workflows**
  - Implement scheduled jobs (via Trigger.dev or similar) that:
    - Periodically call `Agent.run_task` for maintenance tasks
      (e.g., “review pending proposals every hour”).
    - Automatically add governance notes or initiate actions based on
      on-chain / off-chain signals (e.g., when a large proposal is created,
      auto-generate an AI governance note and suggested vote).

- **Sovereign / multi-provider LLM routing**
  - The Python Agent never talks directly to a specific LLM provider. Instead
    it calls the Node `ai-service`, which uses the **Vercel AI SDK v5** to route
    to OpenAI (or other providers such as Groq or an internal Sovereign AICEO
    model).
  - This allows the OI ecosystem to change or mix providers, regions, or
    custom models without modifying the Agent code, aligning with a
    **sovereign intelligence** architecture.

The current design keeps tools, LLM access, and API cleanly separated so these
extensions can be added without changing the core agent logic.


