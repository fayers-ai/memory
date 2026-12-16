"""Frontends that core says register MCP servers."""

from __future__ import annotations

from fai_core.discovery import discover
from fai_core.kinds.frontend.enums import FrontendCapability
from fai_core.kinds.frontend.frontend import Frontend


def mcp_frontends() -> tuple[type[Frontend], ...]:
    """Return the frontends that register MCP servers, read from core."""
    return tuple(
        frontend
        for frontend in discover()
        if issubclass(frontend, Frontend) and frontend.has(FrontendCapability.MCP_SERVERS)
    )
