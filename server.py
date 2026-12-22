"""Unified ASGI server serving Flask portfolio web app and FastMCP on one port."""

from __future__ import annotations

import logging
import os

import uvicorn
from a2wsgi import WSGIMiddleware
from starlette.applications import Starlette
from starlette.routing import Mount, Route

import app as flask_app
import db
import mcp_server

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_unified_app() -> Starlette:
    """Create a single ASGI app serving /, /api/*, /health, /auth/request-token, and /mcp."""
    flask_app._db_initialized = True
    mcp_http_app = mcp_server.mcp.http_app(transport="streamable-http")

    combined = Starlette(
        lifespan=mcp_http_app.lifespan,
        routes=[
            Route("/health", mcp_server.health_endpoint, methods=["GET"]),
            Route("/auth/request-token", mcp_server.request_token_endpoint, methods=["POST"]),
            *mcp_http_app.routes,
            Mount("/", app=WSGIMiddleware(flask_app.app)),
        ],
    )
    combined.add_middleware(mcp_server.BearerAuthMiddleware)
    return combined


if __name__ == "__main__":
    db.init_db_and_seed()
    mcp_server.issue_and_email_one_time_token(label="mcp-startup")
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    uvicorn.run(create_unified_app(), host=host, port=port)
