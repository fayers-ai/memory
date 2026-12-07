"""Tests for the session scope a tool call's path may set."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from mcp_memory.hooks.plugin import MemoryPlugin
from mcp_memory.hooks.tracker import get_scope


@pytest.mark.parametrize("cwd", ["{b}", "../repo-b", "{a}/link-to-b", "sub"])
def test_a_tool_path_in_a_repo_outside_the_workspace_keeps_the_scope(
    tmp_path: Path, cwd: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo_a = tmp_path / "repo-a"
    repo_b = tmp_path / "repo-b"
    repo_b.mkdir()
    repo_a.mkdir()
    (repo_a / "link-to-b").symlink_to(repo_b)
    monkeypatch.chdir(repo_b)
    projects = {repo_a: "repo-a", repo_b: "repo-b"}
    with (
        patch(
            "mcp_memory.hooks.plugin.resolve_project_for_path",
            side_effect=lambda path: next(
                (name for root, name in projects.items() if Path(path).resolve().is_relative_to(root)), None
            ),
        ),
        patch("mcp_memory.hooks.plugin.increment"),
        patch.object(MemoryPlugin, "_maybe_auto_register", return_value=None),
    ):
        plugin = MemoryPlugin()
        plugin.on_hook("TaskStart", task_id="t1", workspace_roots=[str(repo_a)])
        plugin.on_hook(
            "PostToolUse",
            task_id="t1",
            tool_name="execute_command",
            parameters={"cwd": cwd.format(a=repo_a, b=repo_b)},
            workspace_roots=[str(repo_a)],
        )
    assert get_scope("t1") == "repo-a"
