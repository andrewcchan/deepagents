"""Starlette application mounting the custom Deep Agent Web Chat UI.

When running with `langgraph dev` or deploying to LangGraph Platform,
LangGraph Platform attaches this ASGI app alongside the graph under the `http.app` config.
"""

from __future__ import annotations

from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

_STATIC_DIR = Path(__file__).parent / "static"


async def healthz(_request):
    """Health check endpoint."""
    return JSONResponse({"status": "ok", "service": "hosted-deep-agent-server"})


async def index_root(_request):
    """Serve index.html at root."""
    index_file = _STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse({"message": "Static assets not found"})


async def app_root_redirect(_request):
    """Redirect /app to /app/."""
    return RedirectResponse(url="/app/", status_code=308)


app = Starlette(
    routes=[
        Route("/healthz", healthz),
        Route("/", index_root),
        Route("/app", app_root_redirect),
        Mount(
            "/app",
            app=StaticFiles(directory=str(_STATIC_DIR), html=True),
            name="static",
        ),
    ],
)
