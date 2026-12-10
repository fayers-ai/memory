"""Tests for the opt-in embedding index and dense search."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sys
import threading
import time
import types
from typing import TYPE_CHECKING

import numpy as np
import pytest

from mcp_memory.search import semantic

if TYPE_CHECKING:
    from mcp_memory.storage import Storage

_AXES = ("kafka", "tomato")


def _embedder(texts: list[str]) -> list[list[float]]:
    return [[float(text.lower().count(axis)) + 0.01 for axis in _AXES] for text in texts]


def _seed(store: Storage) -> None:
    store.entities.create(
        "p",
        [
            {"name": "Broker", "entityType": "note", "observations": ["kafka kafka retention"]},
            {"name": "Garden", "entityType": "note", "observations": ["tomato plants"]},
        ],
    )


def test_embed_stores_each_entity_once_and_skips_already_embedded(store: Storage) -> None:
    _seed(store)

    assert semantic.embed_entities(store, _embedder, "m") == 2
    assert semantic.embed_entities(store, _embedder, "m") == 0


def test_embed_refreshes_only_entities_whose_text_changed(store: Storage) -> None:
    _seed(store)
    semantic.embed_entities(store, _embedder, "m")
    before = dict(semantic.dense_search(store, _embedder, "m", "p", "kafka", limit=2))
    store.observations.add("p", "Garden", ["kafka kafka kafka kafka"])

    assert semantic.embed_entities(store, _embedder, "m") == 1
    after = dict(semantic.dense_search(store, _embedder, "m", "p", "kafka", limit=2))
    assert after["Garden"] > before["Garden"]
    assert after["Broker"] == before["Broker"]


def test_dense_search_ranks_by_cosine_similarity(store: Storage) -> None:
    _seed(store)
    semantic.embed_entities(store, _embedder, "m")

    hits = semantic.dense_search(store, _embedder, "m", "p", "kafka", limit=2)

    assert [name for name, _ in hits] == ["Broker", "Garden"]
    assert hits[0][1] > hits[1][1]


def test_dense_search_ignores_entities_of_other_models_and_projects(store: Storage) -> None:
    _seed(store)
    semantic.embed_entities(store, _embedder, "other")

    assert semantic.dense_search(store, _embedder, "m", "p", "kafka", limit=2) == []


def test_fuse_rewards_agreement_between_rankings() -> None:
    assert semantic.fuse(["a", "b", "c"], ["c", "b", "d"]) == ["c", "b", "a", "d"]


def test_fused_names_adds_dense_only_hits_after_lexical_ones(store: Storage) -> None:
    store.entities.create(
        "p",
        [
            {"name": "Broker", "entityType": "note", "observations": ["kafka retention"]},
            {"name": "Garden", "entityType": "note", "observations": ["tomato plants"]},
        ],
    )
    semantic.embed_entities(store, _embedder, "m")

    assert semantic.fused_names(store, _embedder, "m", "p", "retention", limit=2) == ["Broker", "Garden"]
    assert semantic.fused_names(store, _embedder, "m", "p", "retention", limit=1) == ["Broker"]


def test_search_in_given_name_order_hydrates_those_entities(store: Storage) -> None:
    _seed(store)

    result = store.reads.search("p", "ignored", ordered_names=["Garden", "Broker"])

    assert [entity.name for entity in result["entities"]] == ["Garden", "Broker"]


def test_fused_names_embeds_new_and_changed_entities_first(store: Storage) -> None:
    _seed(store)
    semantic.fused_names(store, _embedder, "m", "p", "kafka", limit=2)
    store.observations.add("p", "Garden", ["kafka kafka kafka kafka"])

    semantic.fused_names(store, _embedder, "m", "p", "kafka", limit=2)

    assert semantic.embed_entities(store, _embedder, "m") == 0


def test_fused_names_skips_the_embed_scan_while_the_database_is_unchanged(store: Storage) -> None:
    _seed(store)
    semantic.fused_names(store, _embedder, "m", "p", "kafka", limit=2)
    calls: list[list[str]] = []

    def counting(texts: list[str]) -> list[list[float]]:
        calls.append(texts)
        return _embedder(texts)

    semantic.fused_names(store, counting, "m", "p", "kafka", limit=2)

    assert calls == [["kafka"]]


def test_fused_names_embeds_only_entities_of_its_project(store: Storage) -> None:
    _seed(store)
    store.entities.create("q", [{"name": "Other", "entityType": "note", "observations": ["kafka"]}])

    semantic.fused_names(store, _embedder, "m", "p", "kafka", limit=2)

    assert semantic.embed_entities(store, _embedder, "m") == 1


def test_concurrent_searches_embed_each_entity_once_and_one_batch_at_a_time(store: Storage) -> None:
    _seed(store)
    embedded: list[str] = []
    running = [0, 0]
    guard = threading.Lock()

    def slow(texts: list[str]) -> list[list[float]]:
        if texts == ["kafka"]:
            return _embedder(texts)
        with guard:
            running[0] += 1
            running[1] = max(running)
        time.sleep(0.05)
        with guard:
            running[0] -= 1
            embedded.extend(texts)
        return _embedder(texts)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: semantic.fused_names(store, slow, "m", "p", "kafka", limit=2), range(8)))

    assert sorted(embedded) == ["Broker kafka kafka retention", "Garden tomato plants"]
    assert running[1] == 1


def test_search_skips_embedding_while_another_embedder_holds_the_lock(store: Storage) -> None:
    _seed(store)
    calls: list[list[str]] = []

    def counting(texts: list[str]) -> list[list[float]]:
        calls.append(texts)
        return _embedder(texts)

    with semantic.embed_lock(store.connection.path):
        names = semantic.fused_names(store, counting, "m", "p", "kafka", limit=2)

    assert names == ["Broker"]
    assert calls == []
    semantic.fused_names(store, counting, "m", "p", "kafka", limit=2)
    assert semantic.embed_entities(store, _embedder, "m") == 0


def test_fastembed_embedder_runs_small_batches_without_the_onnx_memory_arena(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, dict[str, object]] = {}

    class FakeTextEmbedding:
        def __init__(self, **options: object) -> None:
            calls["init"] = options

        def embed(self, texts: list[str], **options: object) -> list[np.ndarray]:
            calls["embed"] = options
            return [np.zeros(1) for _ in texts]

    monkeypatch.setitem(sys.modules, "fastembed", types.SimpleNamespace(TextEmbedding=FakeTextEmbedding))
    semantic.fastembed_embedder("m", threads=2)(["a"])
    assert calls["init"]["enable_cpu_mem_arena"] is False
    assert calls["embed"]["batch_size"] <= 8
