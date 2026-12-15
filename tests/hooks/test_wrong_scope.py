"""Tests for when the wrong-scope guard lets a memory write to another project through."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

from cline_hooks.core.plugin import plugins_override
import pytest

from mcp_memory import server
from mcp_memory.hooks.plugin import MemoryPlugin
from mcp_memory.hooks.tracker import get_scope
from mcp_memory.models import Relation
from mcp_memory.util.path_resolver import normalize_path

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mcp_memory.storage import Storage
    from tests.conftest import FakeApi


@pytest.fixture(autouse=True)
def _isolate_plugins() -> Iterator[None]:
    """Keep every test off real plugin entry-point discovery."""
    with plugins_override([]):
        yield


def _start(root: Path) -> MemoryPlugin:
    with patch.object(MemoryPlugin, "_maybe_auto_register", return_value=None):
        plugin = MemoryPlugin()
        plugin.on_hook("TaskStart", task_id="t1", workspace_roots=[str(root)])
    return plugin


@pytest.mark.parametrize(("entity", "blocked"), [("task/t", False), ("task/missing", True)])
def test_an_append_to_an_entity_in_another_project_passes_only_when_it_exists(
    live_server: None, store: Storage, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, entity: str, blocked: bool
) -> None:
    monkeypatch.setattr(server, "_db", store)
    store.entities.create("other", [{"name": "task/t", "entityType": "task", "observations": ["start"]}])
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    arguments = {"project": "other", "entityName": entity, "observations": ["more"]}
    result = _start(tmp_path / "repo").on_hook(
        "PreToolUse",
        task_id="t1",
        tool_name="use_mcp_tool",
        parameters={"tool_name": "add_observations", "arguments": json.dumps(arguments)},
    )
    assert (result is not None and result.block is not None) == blocked


@pytest.mark.parametrize(
    ("source", "target", "blocked"),
    [("repo", "other", False), ("other", "repo", False), ("repo", "elsewhere", True)],
)
def test_a_write_to_another_project_passes_when_a_relation_links_the_two_projects(
    live_server: None,
    store: Storage,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    source: str,
    target: str,
    blocked: bool,
) -> None:
    monkeypatch.setattr(server, "_db", store)
    for name in ("repo", "other", "elsewhere"):
        store.entities.create(name, [{"name": f"project/{name}", "entityType": "project", "observations": ["p"]}])
    store.relations.create(source, [Relation(f"project/{source}", f"project/{target}", "uses", target_project=target)])
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    arguments = {"project": "other", "entities": [{"name": "task/new", "entityType": "task", "observations": ["x"]}]}
    result = _start(tmp_path / "repo").on_hook(
        "PreToolUse",
        task_id="t1",
        tool_name="use_mcp_tool",
        parameters={"tool_name": "create_entities", "arguments": json.dumps(arguments)},
    )
    assert (result is not None and result.block is not None) == blocked


def _worktree(tmp_path: Path) -> Path:
    gitdir = tmp_path / "repo" / ".git" / "worktrees" / "feature"
    gitdir.mkdir(parents=True)
    worktree = tmp_path / "worktrees" / "feature"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {gitdir}\n")
    return worktree


def test_a_linked_worktree_of_a_registered_checkout_takes_its_project_and_registers_nothing(
    tmp_path: Path, api: FakeApi
) -> None:
    worktree = _worktree(tmp_path)
    api.results["project-paths"] = {"proj": [normalize_path(str(tmp_path / "repo"))]}
    MemoryPlugin().on_hook("TaskStart", task_id="t1", workspace_roots=[str(worktree)])
    assert get_scope("t1") == "proj"
    assert "register-workspace" not in [op for op, _args in api.calls]
