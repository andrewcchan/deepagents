"""Deep Agent Graph definition for LangGraph Agent Server deployment.

Exposes `agent`, a Deep Agent graph created via `create_deep_agent`.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys

# Ensure workspace libs/deepagents is discoverable
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR / "libs" / "deepagents") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "libs" / "deepagents"))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from deepagents import create_deep_agent  # noqa: E402
from langchain.chat_models import init_chat_model  # noqa: E402
from langchain_core.tools import tool  # noqa: E402


@tool
def calculate(expression: str) -> str:
    """Evaluate a mathematical expression safely.

    Args:
        expression: A mathematical expression string, e.g. '24 * 7' or '100 / 4'.

    Returns:
        The computed numerical result as a string.
    """
    try:
        allowed_chars = set("0123456789+-*/(). %")
        if not all(c in allowed_chars for c in expression):
            return "Error: Expression contains invalid characters."
        # Safe eval of basic math expressions
        result = eval(expression, {"__builtins__": None}, {})  # noqa: S307
        return str(result)
    except Exception as e:
        return f"Error evaluating expression: {e}"


@tool
def search_knowledge_base(query: str) -> str:
    """Search the agent knowledge base for facts and documentation.

    Args:
        query: The search keywords or question.

    Returns:
        Relevant knowledge excerpts matching the query.
    """
    kb = {
        "deep agents": (
            "Deep Agents are advanced autonomous agent architectures built on LangGraph. "
            "They support sub-agent delegation, structured planning with todo lists, "
            "persistent memory backends, and tool orchestration."
        ),
        "agent server": (
            "LangGraph Agent Server (and LangChain Agent Server) is a high-performance "
            "API service for hosting agent graphs. It exposes REST and Server-Sent Event (SSE) "
            "endpoints for managing threads, runs, streaming tokens, and human-in-the-loop interruptions."
        ),
        "precooling": (
            "Precooling lowers building temperature during off-peak hours to reduce energy "
            "consumption and costs during peak electricity tariff windows."
        ),
    }

    q_lower = query.lower()
    matches = [content for key, content in kb.items() if key in q_lower or any(w in key for w in q_lower.split())]
    if matches:
        return "\n\n".join(matches)
    return f"No specific knowledge base entries found for '{query}'. Synthesize a helpful response using general reasoning."


SYSTEM_PROMPT = """You are an intelligent Deep Agent hosted on the LangGraph Agent Server.

You have access to planning, scratchpad reasoning, and specialized tools:
- `calculate`: For accurate mathematical computations.
- `search_knowledge_base`: For finding documentation and architectural details.

When responding to users:
1. Break down multi-step problems systematically.
2. Use tools when factual accuracy or computations are needed.
3. Provide clear, well-structured answers formatted in Markdown.
"""

# Select model based on available environment keys, defaulting to Claude 3.5 Sonnet
model_name = os.environ.get("DEEP_AGENT_MODEL", "anthropic:claude-sonnet-4-6")
try:
    model = init_chat_model(model_name)
except Exception:
    # Fallback to standard OpenAI if Anthropic is not configured
    model = init_chat_model("openai:gpt-4o-mini")

# Export compiled LangGraph agent graph for LangGraph Platform / langgraph dev
agent = create_deep_agent(
    model=model,
    tools=[calculate, search_knowledge_base],
    system_prompt=SYSTEM_PROMPT,
)
