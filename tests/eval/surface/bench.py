"""Measure action-time surfacing on a BEIR dataset: BM25 alone against BM25 plus dense matches over a cosine floor.

Each test query is sent as the message. For each floor it prints the precision of the surfaced hits (the share
relevant to the query), the relevant and irrelevant hits that dense matching adds, and p50/p95 milliseconds
of ``semantic.surface_names``. It needs the ``semantic`` extra unless ``--embed-cache`` holds every vector.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import tempfile
import time

from mcp_memory.search import semantic
from mcp_memory.storage import open_writable
from tests.eval.beir_bench import _PROJECT, _cached_embedder, _dataset, _download, _names, _percentiles, _populate

_LIMIT = 10
_FLOORS = (0.75, 0.8, 0.85, 0.9)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "mcp-memory-beir")
    parser.add_argument("--embed-cache", type=Path, default=Path.home() / ".cache/mcp-memory-beir-embed/vectors.db")
    parser.add_argument("dataset", nargs="?", default="scifact")
    args = parser.parse_args(argv)
    docs, queries, qrels = _dataset(_download(args.dataset, args.cache))
    names = _names(docs)
    doc_of = {name: doc["_id"] for name, doc in zip(names, docs, strict=True)}
    embedder = _cached_embedder(semantic.DEFAULT_MODEL, args.embed_cache)
    with tempfile.TemporaryDirectory() as scratch:
        db = open_writable(Path(scratch) / "bench.db")
        _populate(db, docs, names)
        semantic.embed_entities(db, embedder, semantic.DEFAULT_MODEL)
        lexical = {"relevant": 0, "noise": 0}
        added = {floor: {"relevant": 0, "noise": 0} for floor in _FLOORS}
        millis = []
        for qid, relevant in qrels.items():
            message = queries[qid]
            shown = {entity.name for entity in db.reads.surface_relevant([_PROJECT], message, limit=_LIMIT)}
            for name in shown:
                lexical["relevant" if doc_of[name] in relevant else "noise"] += 1
            start = time.perf_counter()
            semantic.surface_names(db, embedder, semantic.DEFAULT_MODEL, [_PROJECT], message, limit=_LIMIT)
            millis.append((time.perf_counter() - start) * 1000)
            dense = semantic.dense_search(db, embedder, semantic.DEFAULT_MODEL, _PROJECT, message, limit=_LIMIT)
            for floor in _FLOORS:
                extra = [name for name, score in dense if score >= floor and name not in shown]
                for name in extra[: _LIMIT - len(shown)]:
                    added[floor]["relevant" if doc_of[name] in relevant else "noise"] += 1
    print(f"{args.dataset}: {len(qrels)} queries, limit {_LIMIT}")
    print(f"bm25 alone: {_precision(lexical)}")
    for floor, counts in added.items():
        both = {key: lexical[key] + counts[key] for key in lexical}
        print(f"floor {floor}: adds {counts['relevant']} relevant, {counts['noise']} noise; blended {_precision(both)}")
    p50, p95 = _percentiles(millis)
    print(f"surface_names ms p50 {p50:.1f} p95 {p95:.1f} (floor {semantic.SURFACE_MIN_COSINE})")


def _precision(counts: dict[str, int]) -> str:
    total = counts["relevant"] + counts["noise"]
    return f"{counts['relevant']}/{total} relevant ({counts['relevant'] / total:.1%})" if total else "no hits"


if __name__ == "__main__":
    main()
