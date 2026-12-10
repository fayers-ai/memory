"""The query embedder, when semantic search is on and its optional extra is installed."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mcp_memory.config import get_semantic_enabled

if TYPE_CHECKING:
    from mcp_memory.search.semantic import Embedder


def enabled_embedder() -> Embedder | None:
    """Return the process-wide query embedder, loading its model on first use, or None when semantic search is off."""
    if not get_semantic_enabled():
        return None
    try:
        from mcp_memory.search.semantic import query_embedder  # ruff: ignore[import-outside-top-level] - optional extra

        return query_embedder()
    except (ImportError, SystemExit):
        return None
