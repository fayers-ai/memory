"""Relocate the memory database between filesystem locations safely."""

from __future__ import annotations

import errno
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

_PLIST_DB_RE = re.compile(
    r"<key>MCP_MEMORY_DB_PATH</key>\s*<string>([^<]+)</string>",
)
_SYSTEMD_DB_RE = re.compile(r"^Environment=MCP_MEMORY_DB_PATH=(.+)$", re.MULTILINE)

SIDECAR_SUFFIXES = ("-wal", "-shm")


def parse_db_path_from_plist(content: str) -> str | None:
    """Extract the configured DB path from a launchd plist, or None."""
    match = _PLIST_DB_RE.search(content)
    return match.group(1) if match else None


def parse_db_path_from_systemd(content: str) -> str | None:
    """Extract the configured DB path from a systemd unit, or None."""
    match = _SYSTEMD_DB_RE.search(content)
    return match.group(1) if match else None


def _entity_count(path: Path) -> int:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return int(conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0])
    except sqlite3.Error:
        return 0
    finally:
        conn.close()


def _move(source: Path, target: Path) -> None:
    """Rename source to target, copying through a temporary file beside target across filesystems."""
    try:
        source.replace(target)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        fd, name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
        temp = Path(name)
        try:
            with source.open("rb") as original, os.fdopen(fd, "wb") as copy:
                shutil.copyfileobj(original, copy)
                copy.flush()
                os.fsync(copy.fileno())
            temp.replace(target)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
        source.unlink()


def relocate_db(source: Path, target: Path) -> int:
    """Move a memory database from source to target, returning entities moved.

    Checkpoints the WAL into the main file first and refuses to move while the WAL still
    holds writes, so the source stays whole on any failure. Refuses to overwrite a target
    that already contains entities, and removes leftover source sidecar files. A no-op
    (returns 0) when source and target resolve to the same path.
    """
    source = Path(source).expanduser().resolve()
    target = Path(target).expanduser().resolve()

    if not source.exists():
        raise FileNotFoundError(f"Source database not found: {source}")
    if source == target:
        return 0

    if target.exists() and _entity_count(target) > 0:
        raise ValueError(f"Target '{target}' already contains data; refusing to overwrite")

    # Collapse the WAL into the main file. A lock that blocks this leaves a non-empty WAL, checked below.
    conn = sqlite3.connect(str(source))
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.execute("PRAGMA journal_mode=DELETE")
    except sqlite3.OperationalError:
        pass
    finally:
        conn.close()

    wal = Path(f"{source}-wal")
    if wal.exists() and wal.stat().st_size:
        raise OSError(f"{wal} still holds writes; stop every process using {source}, then try again")
    moved = _entity_count(source)

    target.parent.mkdir(parents=True, exist_ok=True)
    for suffix in SIDECAR_SUFFIXES:
        stale = Path(f"{target}{suffix}")
        if stale.exists():
            stale.unlink()
    if target.exists():
        target.unlink()
    _move(source, target)

    for suffix in SIDECAR_SUFFIXES:
        Path(f"{source}{suffix}").unlink(missing_ok=True)

    return moved
