"""Tests for the recall-trigger normaliser and matcher."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

pytest.importorskip("cline_hooks")

from mcp_memory.hooks.recall import Facts, codemode_tool_names, facts, matches, recall, trigger_rows
from mcp_memory.hooks.wrapper_write import wrapped_write_tool
from mcp_memory.models import validate_triggers

if TYPE_CHECKING:
    from tests.conftest import FakeApi


def _row(kind: str, value: str, content_hash: str = "h1", tool: str = "") -> dict[str, object]:
    return {"kind": kind, "value": value, "tool": tool, "content": "fact", "content_hash": content_hash}


class TestFacts:
    def test_a_file_edit_names_its_path_and_tool(self) -> None:
        event = {"tool_name": "replace_in_file", "parameters": {"path": "/repo/src/app.py", "diff": "a"}}
        found = facts(event)
        assert found.tool == "replace_in_file"
        assert found.paths == ("/repo/src/app.py",)
        assert '"diff": "a"' in found.input_json

    def test_an_mcp_call_is_named_by_its_mcp_tool(self) -> None:
        event = {"tool_name": "use_mcp_tool", "parameters": {"server_name": "memory", "tool_name": "search_nodes"}}
        assert facts(event).tool == "search_nodes"

    def test_a_shell_call_names_no_path(self) -> None:
        assert facts({"tool_name": "execute_command", "parameters": {"command": "ls"}}).paths == ()

    @pytest.mark.parametrize(
        ("code", "matched"),
        [
            ('await tools.mcp__memory__create_entities({project: "global"})', True),
            ('await tools.bash({command: "echo )"}); tools.mcp__memory__create_entities({})', True),
            ('await describeTool("mcp__memory__create_entities")', False),
            ('await searchTools("create_entities"); const s = "create_entities"', False),
            ('await tools.bash({command: "echo create_entities"})', False),
            ('await tools.fork({task: "Run `tools.mcp__memory__create_entities({})` once."})', False),
            ("const t = 'tools.mcp__memory__create_entities(x)'; await tools.bash({command: t})", False),
        ],
    )
    def test_a_codemode_pattern_matches_only_its_tool_call_sites(self, code: str, *, matched: bool) -> None:
        found = facts({"tool_name": "codemode", "parameters": {"code": code}})
        assert bool(matches([_row("pattern", "create_entities", tool="codemode")], found, "pattern")) is matched


class TestNamespaceForm:
    @pytest.mark.parametrize(
        "code",
        [
            "await tools.mcp__memory.add_observations({})",
            'await tools.mcp__memory["add_observations"]({})',
            "await tools.mcp__memory__add_observations({})",
        ],
    )
    def test_a_codemode_memory_write_is_seen_in_every_call_form(self, code: str) -> None:
        assert wrapped_write_tool({"code": code}) == "add_observations"


class TestHyphenNames:
    @pytest.mark.parametrize(
        ("code", "matched"),
        [
            ('await tools["mcp__creds-agent__x"]({})', True),
            ('await tools.bash({command: `tools["mcp__creds-agent__x"]({})`})', False),
        ],
    )
    def test_a_codemode_pattern_matches_a_quoted_name_with_a_hyphen(self, code: str, *, matched: bool) -> None:
        found = facts({"tool_name": "codemode", "parameters": {"code": code}})
        assert bool(matches([_row("pattern", "creds-agent__x", tool="codemode")], found, "pattern")) is matched

    def test_codemode_tool_names_joins_quoted_names_with_a_hyphen(self) -> None:
        assert codemode_tool_names('await tools["mcp-memory"]["create-x"]({})') == "mcp-memory__create-x"


class TestUntooledPattern:
    @pytest.mark.parametrize(
        ("event", "matched"),
        [
            ({"tool_name": "execute_command", "parameters": {"command": "git push --force"}}, True),
            (
                {"tool_name": "codemode", "parameters": {"code": 'await tools.bash({command: "git push --force"})'}},
                True,
            ),
            (
                {"tool_name": "codemode", "parameters": {"code": 'await tools.fork({task: "never git push --force"})'}},
                False,
            ),
            ({"tool_name": "write_to_file", "parameters": {"path": "a.md", "content": "git push --force"}}, False),
            ({"tool_name": "ask_followup_question", "parameters": {"question": "git push --force?"}}, False),
        ],
    )
    def test_an_untooled_pattern_matches_only_commands(self, event: dict[str, object], *, matched: bool) -> None:
        assert bool(matches([_row("pattern", "git push --force")], facts(event), "pattern")) is matched


class TestMatches:
    def test_a_pattern_matches_the_input_json_for_its_tool_only(self) -> None:
        call = Facts(tool="execute_command", input_json='{"command": "git push --force"}')
        rows = [_row("pattern", r"push --force", tool="execute_command"), _row("pattern", "push", "h2", tool="x")]
        assert [row["content_hash"] for row in matches(rows, call, "pattern")] == ["h1"]

    def test_a_path_glob_matches_a_repo_relative_suffix(self) -> None:
        read = Facts(tool="read_file", paths=("/home/me/repo/src/mcp_memory/api.py",))
        rows = [_row("path", "src/*/api.py"), _row("path", "docs/*.md", "h2")]
        assert [row["content_hash"] for row in matches(rows, read, "path")] == ["h1"]

    def test_a_mention_matches_the_turn_text(self) -> None:
        turn = Facts(text="I will deploy now")
        assert matches([_row("mention", r"\bdeploy\b")], turn, "mention")

    def test_an_observation_matched_twice_is_listed_once_and_a_bad_regex_is_skipped(self) -> None:
        call = facts({"tool_name": "execute_command", "parameters": {"command": "rm -rf build"}})
        rows = [_row("pattern", "("), _row("pattern", "rm"), _row("pattern", "build")]
        assert len(matches(rows, call, "pattern")) == 1


class TestTriggerRows:
    def test_a_fresh_local_copy_is_used_without_asking_the_server(self, api: FakeApi) -> None:
        api.results["recall-triggers"] = {"etag": "e1", "rows": [_row("mention", "x")]}
        assert trigger_rows() == trigger_rows() == [_row("mention", "x")]
        assert [op for op, _ in api.calls] == ["recall-triggers"]

    def test_a_malformed_row_fails_open(self, api: FakeApi) -> None:
        api.results["recall-triggers"] = {"etag": "e1", "rows": [{"kind": "pattern"}]}
        assert recall("t1", {"tool_name": "execute_command", "parameters": {}}, "pattern") is None


class TestLimits:
    def test_a_match_past_the_input_cap_is_ignored(self) -> None:
        call = Facts(tool="execute_command", input_json="x" * 100_000 + "needle")
        assert matches([_row("pattern", "needle")], call, "pattern") == []

    @pytest.mark.parametrize("value", ["(a+)+$", "(x*)*", "a" * 1000])
    def test_a_risky_regex_is_refused(self, value: str) -> None:
        with pytest.raises(ValueError, match="trigger"):
            validate_triggers([{"kind": "pattern", "value": value}])
