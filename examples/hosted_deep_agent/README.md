# Hosted Deep Agent on LangGraph Agent Server

This example demonstrates how to host a **Deep Agent** using the **LangChain / LangGraph Agent Server** (via `langgraph dev` or `deepagents dev`) and serve a custom web chat frontend that interacts directly with the agent server REST & SSE streaming APIs.

Reference documentation: [Run a local server - LangGraph Docs](https://docs.langchain.com/oss/python/langgraph/local-server).

---

## Architecture Overview

```txt
┌────────────────────────────────────────────────────────┐
│               LangGraph Agent Server                   │
│             (Runs on http://127.0.0.1:2024)            │
├────────────────────────────────┬───────────────────────┤
│    Agent Graph (agent.py)      │    HTTP App (app.py)  │
│  - create_deep_agent           │  - Serves static UI   │
│  - Calculation tool            │  - /healthz           │
│  - Knowledge base tool         │  - /app/*             │
└────────────────────────────────┴───────────────────────┘
                                ▲
                                │ REST & Streaming SSE
                                ▼
┌────────────────────────────────────────────────────────┐
│           Custom Web Chat UI (static/)                 │
│  - Creates threads (POST /threads)                     │
│  - Streams runs (POST /threads/{id}/runs/stream)       │
│  - Real-time token streaming & tool call cards         │
└────────────────────────────────────────────────────────┘
```

---

## Project Structure

```txt
examples/hosted_deep_agent/
├── pyproject.toml         # Dependencies & configuration
├── langgraph.json         # LangGraph server manifest
├── agent.py               # Deep Agent graph definition (`agent = create_deep_agent(...)`)
├── app.py                 # Starlette app serving the chat UI & health endpoints
├── static/                # Companion Web Chat UI
│   ├── index.html         # HTML layout & marked markdown parser
│   ├── style.css          # Responsive styling & tool card animations
│   └── app.js             # Client for LangGraph REST & SSE endpoints
├── tests/
│   └── test_hosted_agent.py # Automated unit tests
└── README.md
```

---

## Quickstart

### 1. Install Dependencies

From the workspace root or example folder:

```bash
uv pip install -e libs/deepagents
uv pip install "langgraph-cli[inmem]" starlette uvicorn
```

Or using `uv`:

```bash
uv sync --project libs/deepagents
```

### 2. Configure Environment Variables

Create a `.env` file in `examples/hosted_deep_agent/.env` (or in repository root):

```bash
# Model Provider Keys (one or more)
ANTHROPIC_API_KEY=your_anthropic_api_key
# or
OPENAI_API_KEY=your_openai_api_key

# Optional: LangSmith Tracing & Server Keys
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_TRACING=true
```

---

## Running the Server

### Option A: Using `langgraph dev` (Recommended)

Navigate to `examples/hosted_deep_agent/` and launch the local agent server:

```bash
cd examples/hosted_deep_agent
langgraph dev
```

Output:

```txt
INFO:langgraph_api.cli:

        Welcome to

╦  ┌─┐┌┐┌┌─┐╔═╗┬─┐┌─┐┌─┐┬ ┬
║  ├─┤││││ ┬║ ╦├┬┘├─┤├─┘├─┤
╩═╝┴ ┴┘└┘└─┘╚═╝┴└─┴ ┴┴  ┴ ┴

- 🚀 API: http://127.0.0.1:2024
- 🎨 Studio UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
- 📚 API Docs: http://127.0.0.1:2024/docs
```

### Option B: Standalone Uvicorn (Direct ASGI Frontend)

To test the frontend UI server directly:

```bash
uv run --project libs/deepagents uvicorn examples.hosted_deep_agent.app:app --port 8000 --reload
```

---

## Interacting with the Frontend

Once `langgraph dev` is running:

1. **Open the Web Chat UI**:
   Navigate to **`http://127.0.0.1:2024/app`** (or `http://127.0.0.1:2024/`) in your browser.
2. **Send Prompts**:
   - Ask general questions or test reasoning.
   - Test tools:
     - *"Calculate (15 * 80) / 4 + 100"*
     - *"Search the knowledge base for deep agents and explain their architecture."*
3. **Inspect Streaming & Tool Calls**:
   The UI receives Server-Sent Events from `POST /threads/{thread_id}/runs/stream`, displaying tool execution cards and streaming responses in real time.

---

## Running the Automated Tests

Run the test suite to verify graph compilation, tools, and Starlette routing:

```bash
uv run --project libs/deepagents --group test pytest examples/hosted_deep_agent/tests/
```
