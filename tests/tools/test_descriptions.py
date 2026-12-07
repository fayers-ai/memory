"""Tests for the observation selector wording in tool descriptions."""

from __future__ import annotations

import asyncio

import pytest

from mcp_memory import server


@pytest.mark.parametrize("name", ["delete_observations", "restore_observations"])
def test_description_says_one_selector_is_required(name: str) -> None:
    tool = next(t for t in asyncio.run(server.mcp.list_tools()) if t.name == name)
    assert "Pass one or both." in (tool.description or "")
