"""Opt-in local embeddings for semantic search, built with the ``semantic`` extra.

Each entity's name and live observations are embedded into one unit vector stored as a float32
BLOB. Dense search scores every stored vector of a project by dot product and returns the top hits.
Blended search fuses the lexical and dense rankings with reciprocal rank fusion.
"""

from __future__ import annotations

from collections.abc import Callable
import functools
import hashlib
import threading
from typing import TYPE_CHECKING
import weakref

import numpy as np

from mcp_memory.storage import open_writable
from mcp_memory.util.atomic_write import locked

if TYPE_CHECKING:
    from contextlib import AbstractContextManager
    from datetime import datetime
    from pathlib import Path

    from mcp_memory.storage import Storage
    from mcp_memory.storage.connection import Connection

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
_BATCH = 64
_ONNX_BATCH = 8
_POOL = 100
_RRF_OFFSET = 60
EMBED_THREADS = 4
# The longest a search waits for its project's embed before it ranks with the vectors already stored.
REFRESH_WAIT_SECONDS = 2.0
# The lowest cosine similarity at which a dense-only match is surfaced. `just bench-surface` measures it.
SURFACE_MIN_COSINE = 0.85

Embedder = Callable[[list[str]], list[list[float]]]
_Vectors = tuple[list[str], np.ndarray]
_vector_cache: weakref.WeakKeyDictionary[Connection, dict[tuple[str, str], tuple[tuple[int, int], _Vectors]]] = (
    weakref.WeakKeyDictionary()
)
_fresh_tokens: weakref.WeakKeyDictionary[Connection, dict[tuple[str, str], tuple[int, int]]] = (
    weakref.WeakKeyDictionary()
)


def fastembed_embedder(model: str = DEFAULT_MODEL, threads: int | None = None) -> Embedder:
    """Return an embedder running ``model`` locally through ONNX on ``threads`` threads, downloading it on first use."""
    try:
        from fastembed import TextEmbedding  # ruff: ignore[import-outside-top-level] - optional extra
    except ImportError as error:
        raise SystemExit("semantic search needs the extra: uv tool install 'mcp-memory[semantic]'") from error
    engine = TextEmbedding(model_name=model, threads=threads, enable_cpu_mem_arena=False)
    return lambda texts: [vector.tolist() for vector in engine.embed(texts, batch_size=_ONNX_BATCH)]


@functools.cache
def query_embedder() -> Embedder:
    """Return the process-wide query embedder for the default model, loading it on first use."""
    return fastembed_embedder(threads=EMBED_THREADS)


def embed_lock(db_path: Path, *, blocking: bool = True) -> AbstractContextManager[bool]:
    """Return the lock that lets one embedder at a time, in any process, write vectors to the database at ``db_path``.

    Yields whether the lock is held, which is False only when not ``blocking`` and another embedder holds it.
    """
    return locked(db_path.with_name(f"{db_path.name}.embed.lock"), blocking=blocking)


def _unit_blobs(embedder: Embedder, texts: list[str]) -> list[bytes]:
    vectors = np.asarray(embedder(texts), dtype=np.float32)
    return [row.tobytes() for row in vectors / np.linalg.norm(vectors, axis=1, keepdims=True)]


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def embed_entities(db: Storage, embedder: Embedder, model: str, project: str | None = None) -> int:
    """Embed every live entity, of ``project`` if given, with no current vector for ``model`` and return how many."""
    scope = "" if project is None else " AND e.project_id = (SELECT id FROM projects WHERE name = ?)"
    rows = db.connection.query_all(
        "SELECT e.id, e.name || ' ' || COALESCE((SELECT GROUP_CONCAT(content, ' ') FROM ("
        "SELECT content FROM observations o WHERE o.entity_id = e.id AND o.deleted_at IS NULL ORDER BY o.id"
        ")), '') AS text, v.content_hash FROM entities e "
        "LEFT JOIN entity_embeddings v ON v.entity_id = e.id AND v.model = ? WHERE e.deleted_at IS NULL" + scope,
        (model,) if project is None else (model, project),
    )
    hashed = [(row["id"], row["text"], _text_hash(row["text"]), row["content_hash"]) for row in rows]
    stale = [(entity_id, text, digest) for entity_id, text, digest, stored in hashed if digest != stored]
    for start in range(0, len(stale), _BATCH):
        batch = stale[start : start + _BATCH]
        blobs = _unit_blobs(embedder, [text for _, text, _ in batch])
        with db.connection.transaction():
            db.connection.write_many(
                "INSERT OR REPLACE INTO entity_embeddings (entity_id, model, vector, content_hash) VALUES (?, ?, ?, ?)",
                [(entity_id, model, blob, digest) for (entity_id, _, digest), blob in zip(batch, blobs, strict=True)],
            )
    return len(stale)


def _change_token(connection: Connection) -> tuple[int, int]:
    version = connection.query_one("PRAGMA data_version")
    return (version[0] if version else 0, connection.total_changes)


def _refresh_project(db: Storage, embedder: Embedder, model: str, project: str) -> None:
    """Embed the new and changed entities of ``project`` on a thread, waiting up to ``REFRESH_WAIT_SECONDS`` for it.

    The scan runs only after the database changes. While another embedder holds ``embed_lock``, the thread skips the
    embed, so search ranks with the vectors already stored.
    """
    fresh = _fresh_tokens.setdefault(db.connection, {})
    if fresh.get((model, project)) == _change_token(db.connection):
        return

    def refresh() -> None:
        with embed_lock(db.connection.path, blocking=False) as held:
            if held:
                embed_entities(db, embedder, model, project)
                fresh[model, project] = _change_token(db.connection)

    worker = threading.Thread(target=refresh, name=f"embed-{project}", daemon=True)
    worker.start()
    worker.join(REFRESH_WAIT_SECONDS)


def _project_vectors(db: Storage, model: str, project: str) -> _Vectors:
    """Return the names and stacked vectors of ``project``, reloaded only after the database changes."""
    connection = db.connection
    token = _change_token(connection)
    cached = _vector_cache.setdefault(connection, {}).get((model, project))
    if cached and cached[0] == token:
        return cached[1]
    rows = connection.query_all(
        "SELECT e.name, v.vector FROM entity_embeddings v JOIN entities e ON e.id = v.entity_id "
        "JOIN projects p ON p.id = e.project_id WHERE v.model = ? AND p.name = ? AND e.deleted_at IS NULL",
        (model, project),
    )
    vectors = [row["name"] for row in rows], np.array([np.frombuffer(row["vector"], dtype=np.float32) for row in rows])
    _vector_cache[connection][model, project] = (token, vectors)
    return vectors


def dense_search(
    db: Storage, embedder: Embedder, model: str, project: str, query: str, *, limit: int
) -> list[tuple[str, float]]:
    """Return the ``limit`` entity names of ``project`` closest to ``query`` with their cosine similarity."""
    names, matrix = _project_vectors(db, model, project)
    if not names:
        return []
    scores = np.einsum("ij,j->i", matrix, np.frombuffer(_unit_blobs(embedder, [query])[0], dtype=np.float32))
    best = np.argsort(-scores)[:limit]
    return [(names[i], float(scores[i])) for i in best]


def surface_names(
    db: Storage, embedder: Embedder, model: str, projects: list[str], message: str, *, limit: int
) -> list[tuple[str, str]]:
    """Return up to ``limit`` (project, name) pairs nearest ``message`` at ``SURFACE_MIN_COSINE`` or more, best first.

    A project with no vectors yet is skipped, not embedded, so a call stays fast until ``mcp-memory embed`` runs.
    """
    hits: list[tuple[float, str, str]] = []
    for project in projects:
        if not _project_vectors(db, model, project)[0]:
            continue
        _refresh_project(db, embedder, model, project)
        found = dense_search(db, embedder, model, project, message, limit=limit)
        hits += [(score, project, name) for name, score in found if score >= SURFACE_MIN_COSINE]
    return [(project, name) for _, project, name in sorted(hits, reverse=True)[:limit]]


def fuse(*rankings: list[str]) -> list[str]:
    """Return the names of all ``rankings`` best first by reciprocal rank fusion, ties in first-seen order."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, name in enumerate(ranking):
            scores[name] = scores.get(name, 0.0) + 1 / (_RRF_OFFSET + rank)
    return sorted(scores, key=lambda name: -scores[name])


def fused_names(
    db: Storage,
    embedder: Embedder,
    model: str,
    project: str,
    query: str,
    *,
    limit: int,
    now: datetime | None = None,
) -> list[str]:
    """Return up to ``limit`` entity names of ``project`` ranked by fusing lexical search with dense search.

    New and changed entities of ``project`` are embedded first, so dense search sees current text.
    """
    _refresh_project(db, embedder, model, project)
    pool = max(limit, _POOL)
    lexical = db.reads.search(project, query, limit=pool, now=now, compact=True, include_relations=False)["entities"]
    dense = dense_search(db, embedder, model, project, query, limit=pool)
    return fuse([entity.name for entity in lexical], [name for name, _ in dense])[:limit]


def embed_database(path: Path, model: str) -> int:
    """Embed the new and changed entities of the database at ``path`` with ``model`` and return how many.

    It waits for ``embed_lock`` first, so it never embeds while the server does.
    """
    db = open_writable(path)
    try:
        with embed_lock(path):
            return embed_entities(db, fastembed_embedder(model, threads=EMBED_THREADS), model)
    finally:
        db.connection.close()
