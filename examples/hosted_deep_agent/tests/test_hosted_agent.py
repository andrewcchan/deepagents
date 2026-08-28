"""Automated unit tests for Hosted Deep Agent Server example."""

import sys
from pathlib import Path

# Ensure workspace root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from starlette.testclient import TestClient  # noqa: E402
from examples.hosted_deep_agent.agent import agent, calculate, search_knowledge_base  # noqa: E402
from examples.hosted_deep_agent.app import app  # noqa: E402


def test_agent_graph_initialization():
    """Verify that the deep agent graph compiles successfully."""
    assert agent is not None
    # Verify graph contains runnable methods
    assert hasattr(agent, "invoke") or hasattr(agent, "ainvoke")


def test_calculate_tool():
    """Test safe arithmetic calculator tool."""
    assert calculate.invoke({"expression": "10 * 5"}) == "50"
    assert calculate.invoke({"expression": "100 / 4"}) == "25.0"
    assert "Error" in calculate.invoke({"expression": "import os; os.system('echo hi')"})


def test_search_knowledge_base_tool():
    """Test knowledge base lookup tool."""
    res = search_knowledge_base.invoke({"query": "deep agents"})
    assert "autonomous agent" in res.lower()

    res_empty = search_knowledge_base.invoke({"query": "quantum computing"})
    assert "No specific knowledge base entries" in res_empty


def test_app_healthz_endpoint():
    """Test Starlette health check endpoint."""
    client = TestClient(app)
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "ok"


def test_app_static_index_route():
    """Test serving index.html from static app root."""
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "Deep Agent" in response.text
