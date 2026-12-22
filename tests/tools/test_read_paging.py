"""Paging of the read tools: limit, cursor, next_cursor and total."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tests.test_server import tools

if TYPE_CHECKING:
    from mcp_memory.storage import Storage


def _seed(db: Storage, count: int = 25) -> None:
    db.entities.create(
        "proj",
        [{"name": f"item-{i:02d}", "entityType": "task", "observations": ["paging marker"]} for i in range(count)],
    )


def _names(result: dict[str, Any]) -> list[str]:
    return [entity["name"] for entity in result["entities"]]


def _walk(call: Any) -> tuple[list[str], dict[str, Any]]:
    """Follow next_cursor to the end, returning every name in order and the first page."""
    first = call(None)
    names, page = [], first
    while True:
        names += _names(page)
        if "next_cursor" not in page:
            return names, first
        page = call(page["next_cursor"])


class TestReadGraphPaging:
    def test_first_page_keeps_today_size_and_reports_total(self, server_db: Storage) -> None:
        _seed(server_db)
        page = tools.read_graph("proj", compact=True)
        assert len(page["entities"]) == 10
        assert page["total"] == 25
        assert "next_cursor" in page

    def test_following_the_cursor_visits_every_entity_once(self, server_db: Storage) -> None:
        _seed(server_db)
        names, first = _walk(lambda cursor: tools.read_graph("proj", compact=True, limit=7, cursor=cursor))
        assert len(names) == len(set(names)) == 25
        assert first["total"] == 25

    def test_last_page_has_no_cursor(self, server_db: Storage) -> None:
        _seed(server_db, 10)
        page = tools.read_graph("proj", compact=True)
        assert "next_cursor" not in page
        assert page["total"] == 10

    def test_bad_cursor_is_an_error(self, server_db: Storage) -> None:
        _seed(server_db, 3)
        assert "cursor" in tools.read_graph("proj", cursor="nope")["error"]


class TestSearchNodesPaging:
    def test_following_the_cursor_visits_every_match_once(self, server_db: Storage) -> None:
        _seed(server_db)
        names, first = _walk(lambda cursor: tools.search_nodes("proj", "paging", compact=True, limit=8, cursor=cursor))
        assert len(names) == len(set(names)) == 25
        assert first["total"] == 25

    def test_pages_match_one_big_search(self, server_db: Storage) -> None:
        _seed(server_db)
        whole = _names(tools.search_nodes("proj", "paging", compact=True, limit=25))
        names, _ = _walk(lambda cursor: tools.search_nodes("proj", "paging", compact=True, limit=6, cursor=cursor))
        assert names == whole

    def test_semantic_order_pages_the_same_way(self, server_db: Storage, monkeypatch: Any) -> None:
        _seed(server_db)
        order = [f"item-{i:02d}" for i in reversed(range(25))]
        monkeypatch.setattr("mcp_memory.server._semantic_order", lambda *args: order[: args[3]])
        names, first = _walk(lambda cursor: tools.search_nodes("proj", "paging", compact=True, limit=9, cursor=cursor))
        assert names == order
        assert first["total"] == 25


class TestSearchAllProjectsPaging:
    def test_following_the_cursor_visits_every_match_once(self, server_db: Storage) -> None:
        _seed(server_db)
        seen: list[str] = []
        cursor = None
        while True:
            page = tools.search_all_projects("paging", compact=True, limit=10, cursor=cursor)
            seen += [e["name"] for g in page["results"].values() for e in g["entities"]]
            cursor = page.get("next_cursor")
            if cursor is None:
                break
        assert len(seen) == len(set(seen)) == 25
        assert page["total"] == 25


class TestListMetadataPaging:
    def test_unlimited_without_a_limit(self, server_db: Storage) -> None:
        for i in range(12):
            server_db.entities.create(f"p{i:02d}", [{"name": "x", "entityType": "task", "observations": ["o"]}])
        result = tools.list_metadata("projects")
        assert len(result["projects"]) >= 12
        assert "next_cursor" not in result
        assert result["total"] == len(result["projects"])

    def test_following_the_cursor_visits_every_project_once(self, server_db: Storage) -> None:
        for i in range(12):
            server_db.entities.create(f"p{i:02d}", [{"name": "x", "entityType": "task", "observations": ["o"]}])
        every = tools.list_metadata("projects")["projects"]
        seen: list[str] = []
        cursor = None
        while True:
            page = tools.list_metadata("projects", limit=5, cursor=cursor)
            seen += page["projects"]
            cursor = page.get("next_cursor")
            if cursor is None:
                break
        assert seen == every


class TestSemanticOnlyHits:
    def test_cursor_continues_past_the_text_matches(self, server_db: Storage, monkeypatch: Any) -> None:
        _seed(server_db, 5)
        server_db.entities.create(
            "proj", [{"name": f"dense-{i}", "entityType": "task", "observations": ["unrelated"]} for i in range(5)]
        )
        order = [f"item-{i:02d}" for i in range(5)] + [f"dense-{i}" for i in range(5)]
        monkeypatch.setattr("mcp_memory.server._semantic_order", lambda *args: order[: args[3]])
        names, first = _walk(lambda cursor: tools.search_nodes("proj", "paging", compact=True, limit=5, cursor=cursor))
        assert first["total"] > 5
        assert "next_cursor" in first
        assert names == order
