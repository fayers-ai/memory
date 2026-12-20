"""Tests for the pruned tool input schemas advertised by tools/list."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
import pytest

from mcp_memory import server
from mcp_memory.models import VALID_ENTITY_TYPES


def _schema_nodes(node: object) -> Iterator[dict[str, Any]]:
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _schema_nodes(value)
    elif isinstance(node, list):
        for item in node:
            yield from _schema_nodes(item)


def _input_schemas() -> list[dict[str, Any]]:
    return [tool.input_schema for tool in asyncio.run(server.mcp.list_tools())]


class TestPrunedInputSchemas:
    def test_unknown_arguments_are_not_allowed_except_where_hidden_arguments_are_accepted(self) -> None:
        tools = {tool.name: tool.input_schema for tool in asyncio.run(server.mcp.list_tools())}
        assert "additionalProperties" not in tools["read_graph"]
        assert tools["create_entities"]["additionalProperties"] is False

    def test_no_string_titles(self) -> None:
        for schema in _input_schemas():
            assert not [n for n in _schema_nodes(schema) if isinstance(n.get("title"), str)]

    def test_no_null_branches(self) -> None:
        for schema in _input_schemas():
            assert not [n for n in _schema_nodes(schema) if n == {"type": "null"}]

    def test_no_null_defaults(self) -> None:
        for schema in _input_schemas():
            assert not [n for n in _schema_nodes(schema) if "default" in n and n["default"] is None]

    def test_optional_argument_keeps_its_type(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
        assert tools["read_graph"].input_schema["properties"]["max_observation_chars"] == {"type": "integer"}

    def test_tool_titles_are_kept(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
        assert tools["read_graph"].title == "Read graph"

    def test_create_relations_declares_relation_keys(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
        relation = tools["create_relations"].input_schema["properties"]["relations"]["items"]
        assert sorted(relation["properties"]) == ["source", "target", "target_project", "type"]
        assert sorted(relation["required"]) == ["source", "target", "type"]

    def test_create_entities_declares_inline_relation_keys(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
        entity = tools["create_entities"].input_schema["properties"]["entities"]["items"]
        relation = entity["properties"]["relations"]["items"]
        assert sorted(relation["required"]) == ["target", "type"]


@pytest.mark.usefixtures("server_db")
class TestValidationUnchanged:
    def test_omitted_optional_argument_succeeds(self) -> None:
        asyncio.run(server.mcp.call_tool("read_graph", {"project": "p"}))

    def test_explicit_null_optional_argument_succeeds(self) -> None:
        asyncio.run(server.mcp.call_tool("read_graph", {"project": "p", "max_observation_chars": None}))

    def test_wrong_type_argument_is_rejected(self) -> None:
        with pytest.raises(ToolError):
            asyncio.run(server.mcp.call_tool("read_graph", {"project": "p", "compact": "notabool"}))

    def test_a_missing_relation_target_suggests_creating_it_in_the_same_call(self) -> None:
        entity = {"name": "pattern/x", "entityType": "pattern", "observations": ["a"]}
        entity["relations"] = [{"target": "feature/p/missing", "type": "relates-to"}]
        error = server.create_entities("p", [entity]).content[0].text
        assert error.startswith("Target entity 'feature/p/missing' not found in project 'p'")
        assert "in the same create_entities call" in error
        assert "type prefix" in error

    def test_a_missing_feature_target_lists_features_sharing_a_keyword(self) -> None:
        feature = {"name": "feature/p/pi-hooks", "entityType": "feature", "observations": ["a"]}
        feature["relations"] = [{"target": "project/p", "type": "part-of"}]
        server.create_entities("p", [feature])
        entity = {"name": "pattern/x", "entityType": "pattern", "observations": ["a"]}
        entity["relations"] = [{"target": "feature/p/extensions-for-pi", "type": "relates-to"}]
        error = server.create_entities("p", [entity]).content[0].text
        assert "Features sharing a keyword with it: 'feature/p/pi-hooks'" in error

    def test_a_feature_matching_more_keywords_is_ranked_and_not_left_in_the_spelling_list(self) -> None:
        for name in ("pi-tool-use", "guides-for-pi-and-extensions"):
            feature = {"name": f"feature/p/{name}", "entityType": "feature", "observations": ["a"]}
            feature["relations"] = [{"target": "project/p", "type": "part-of"}]
            server.create_entities("p", [feature])
        entity = {"name": "pattern/x", "entityType": "pattern", "observations": ["a"]}
        entity["relations"] = [{"target": "feature/p/pi-extensions", "type": "relates-to"}]
        error = server.create_entities("p", [entity]).content[0].text
        ranked = "'feature/p/guides-for-pi-and-extensions', 'feature/p/pi-tool-use'"
        assert f"Features sharing a keyword with it: {ranked}" in error
        assert error.count("guides-for-pi-and-extensions") == 1

    def test_a_missing_relation_target_in_another_project_says_to_create_it_there(self) -> None:
        entity = {"name": "pattern/x", "entityType": "pattern", "observations": ["a"]}
        entity["relations"] = [{"target": "feature/q/missing", "type": "relates-to", "target_project": "q"}]
        error = server.create_entities("p", [entity]).content[0].text
        assert error.startswith("Target entity 'feature/q/missing' not found: project 'q' does not exist")
        assert "create it in project 'q' first" in error

    def test_a_soft_deleted_relation_target_points_to_restore_not_create(self) -> None:
        for project, target_project in [("p", None), ("q", "q")]:
            gone = {"name": f"feature/{project}/gone", "entityType": "feature", "observations": ["a"]}
            gone["relations"] = [{"target": f"project/{project}", "type": "part-of"}]
            server.create_entities(project, [gone])
            server.delete_entity(project, gone["name"])
            entity = {"name": "pattern/x", "entityType": "pattern", "observations": ["a"]}
            entity["relations"] = [{"target": gone["name"], "type": "relates-to", "target_project": target_project}]
            error = server.create_entities("p", [entity]).content[0].text
            assert f"restore_entity(project='{project}', name='{gone['name']}')" in error
            assert "create it" not in error

    def test_task_without_relation_is_shown_only_the_implements_shape(self) -> None:
        with pytest.raises(ValueError, match=r"requires at least one relation") as error:
            server._validate_and_extract_relations("p", [{"name": "task/x", "entityType": "task", "observations": []}])
        assert "relates-to" not in str(error.value)
        assert "type:'implements'" in str(error.value)

    def test_context_window_arguments_are_accepted_but_hidden_and_include_seen_is_advertised(self) -> None:
        asyncio.run(server.mcp.call_tool("read_graph", {"project": "p", "context_window_id": "w", "context_turn": 1}))
        tools = {tool.name: tool for tool in asyncio.run(server.mcp.list_tools())}
        properties = tools["read_graph"].input_schema["properties"]
        assert "include_seen" in properties
        assert not {"context_window_id", "context_turn"} & properties.keys()


class TestCreateEntitiesEntityTypeEnum:
    def test_entity_type_lists_the_valid_types(self) -> None:
        tools = {tool.name: tool.input_schema for tool in asyncio.run(server.mcp.list_tools())}
        entity_type = tools["create_entities"]["properties"]["entities"]["items"]["properties"]["entityType"]
        assert set(entity_type["enum"]) == VALID_ENTITY_TYPES
