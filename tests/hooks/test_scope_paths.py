"""Tests for the session scope a tool call's path may set."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from mcp_memory.hooks.plugin import (
    MemoryPlugin,
    _check_memory_scope,
    _record_scope_from_parameters,
    _task_scope,
    _workspace_entity_note,
)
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


def test_a_home_dir_session_is_not_rescoped_by_a_nested_repo_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "someuser"
    nested = home / "nested-repo"
    nested.mkdir(parents=True)
    monkeypatch.setattr(Path, "home", lambda: home)
    roots = [str(home)]
    with patch(
        "mcp_memory.hooks.plugin.resolve_project_for_path",
        side_effect=lambda path: "nested-project" if Path(path).is_relative_to(nested) else None,
    ):
        _task_scope("t1", roots)
        _record_scope_from_parameters("t1", "read_file", {"path": str(nested / "f.py")}, roots)
        scope = _task_scope("t1", roots)
    assert _workspace_entity_note(roots) is None
    assert _check_memory_scope("t1", scope, "create_entities", {"project": "someuser"}) is None


def test_a_registered_project_in_a_later_root_sets_the_scope(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "someuser"
    nested = home / "nested-repo"
    nested.mkdir(parents=True)
    monkeypatch.setattr(Path, "home", lambda: home)
    with patch(
        "mcp_memory.hooks.plugin.resolve_project_for_path",
        side_effect=lambda path: "nested-project" if Path(path).is_relative_to(nested) else None,
    ):
        assert _task_scope("t1", [str(home), str(nested)]) == "nested-project"
