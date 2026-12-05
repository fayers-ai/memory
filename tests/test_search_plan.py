from __future__ import annotations

from typing import TYPE_CHECKING

from mcp_memory.storage.operations import reads

if TYPE_CHECKING:
    from mcp_memory.storage import Storage


def test_search_scans_the_fts_index_before_looking_up_entities(store: Storage) -> None:
    store.entities.create(
        "proj", [{"name": f"doc/{i}", "entityType": "doc", "observations": ["text"]} for i in range(50)]
    )
    filter_sql, filter_params = reads._search_nodes_filters("proj", None, None, None, None)
    plan = [
        row["detail"]
        for row in store.reads._conn.query_all(
            "EXPLAIN QUERY PLAN " + reads._SEARCH_SQL + filter_sql, ["text", *filter_params]
        )
    ]
    fts = next(i for i, detail in enumerate(plan) if detail.startswith("SCAN fts"))
    entities = next(i for i, detail in enumerate(plan) if detail.startswith("SEARCH e "))
    assert fts < entities, plan
