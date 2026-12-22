"""Timestamped SQLite backups of the memory database."""

from __future__ import annotations

from collections.abc import Callable, Hashable
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import re
import shutil
import sqlite3

from mcp_memory.config import (
    get_backup_dir,
    get_backup_keep_all_hours,
    get_backup_keep_daily,
    get_backup_keep_monthly,
    get_backup_keep_weekly,
    get_db_path,
)

_STAMP_FORMAT = "%Y%m%dT%H%M%S%fZ"
_LEGACY_STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
_MONTHS_PER_YEAR = 12
_SIDECAR_SUFFIXES = ("-wal", "-shm")
_TRANSCRIPT_SUFFIX = ".jsonl"


def _copy_snapshot(db_path: Path, destination_path: Path) -> None:
    """Copy a consistent snapshot of the database at ``db_path`` to ``destination_path``."""
    source = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    destination = sqlite3.connect(destination_path)
    try:
        source.backup(destination)
        destination.execute("PRAGMA journal_mode=DELETE")
    finally:
        destination.close()
        source.close()


def create_backup(db_path: Path, backup_dir: Path, now: datetime) -> Path:
    """Copy a consistent snapshot of the database into ``backup_dir`` and return the new file's path."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"{db_path.stem}-{now.strftime(_STAMP_FORMAT)}{db_path.suffix}"
    partial = target.with_name(target.name + ".partial")
    try:
        _copy_snapshot(db_path, partial)
        partial.replace(target)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    return target


def _parse_stamp(stamp: str) -> datetime:
    """Parse a backup timestamp in the current microsecond format or the older whole-second one."""
    fmt = _STAMP_FORMAT if len(stamp) == len("20260304T050607000000Z") else _LEGACY_STAMP_FORMAT
    return datetime.strptime(stamp, fmt).replace(tzinfo=UTC)


def _timestamped(backup_dir: Path, name_template: Path) -> list[tuple[datetime, Path]]:
    """Return the files in ``backup_dir`` named after ``name_template`` with their timestamps, newest first."""
    stamp = r"(\d{8}T\d{6}(?:\d{6})?Z)"
    pattern = re.compile(rf"{re.escape(name_template.stem)}-{stamp}{re.escape(name_template.suffix)}")
    found = [(_parse_stamp(match[1]), path) for path in backup_dir.iterdir() if (match := pattern.fullmatch(path.name))]
    return sorted(found, reverse=True)


def _newest_per_bucket(backups: list[tuple[datetime, Path]], bucket: Callable[[datetime], Hashable]) -> set[Path]:
    """Return the newest backup of each bucket; ``backups`` is newest first."""
    newest: dict[Hashable, Path] = {}
    for stamp, path in backups:
        newest.setdefault(bucket(stamp), path)
    return set(newest.values())


def prune_backups(
    backup_dir: Path,
    name_template: Path,
    now: datetime,
    *,
    keep_daily: int,
    keep_weekly: int,
    keep_monthly: int,
    keep_all_hours: float,
) -> None:
    """Delete the files named after ``name_template`` (its stem and suffix) outside the tiered retention windows.

    Keeps every backup from the last ``keep_all_hours`` hours, then the newest per day for ``keep_daily`` days,
    per ISO week for ``keep_weekly`` weeks and per month for ``keep_monthly`` months.
    """
    backups = _timestamped(backup_dir, name_template)
    daily = [(stamp, path) for stamp, path in backups if now - stamp < timedelta(days=keep_daily)]
    weekly = [(stamp, path) for stamp, path in backups if now - stamp < timedelta(weeks=keep_weekly)]
    monthly = [
        (stamp, path)
        for stamp, path in backups
        if (now.year - stamp.year) * _MONTHS_PER_YEAR + now.month - stamp.month < keep_monthly
    ]
    keep = {path for stamp, path in backups if now - stamp < timedelta(hours=keep_all_hours)}
    keep |= _newest_per_bucket(daily, lambda stamp: stamp.date())
    keep |= _newest_per_bucket(weekly, lambda stamp: stamp.isocalendar()[:2])
    keep |= _newest_per_bucket(monthly, lambda stamp: (stamp.year, stamp.month))
    for _, path in backups:
        if path not in keep:
            path.unlink()
            for suffix in _SIDECAR_SUFFIXES:
                path.with_name(path.name + suffix).unlink(missing_ok=True)


def _unchanged_since_newest(db_path: Path, backup_dir: Path) -> Path | None:
    """Return the newest backup when neither the database nor its WAL changed since it was written."""
    if not backup_dir.is_dir() or not (existing := _timestamped(backup_dir, db_path)):
        return None
    newest = existing[0][1]
    sources = [db_path.with_name(db_path.name + suffix) for suffix in ("", "-wal")]
    changed = max((source.stat().st_mtime_ns for source in sources if source.exists()), default=0)
    return newest if changed <= newest.stat().st_mtime_ns else None


def backup_database() -> Path:
    """Back up the configured database now, prune per the retention settings, and return the new file.

    Where the database is unchanged since the newest backup, makes no new file and returns that backup.
    """
    db_path = get_db_path()
    backup_dir = get_backup_dir()
    now = datetime.now(UTC)
    created = _unchanged_since_newest(db_path, backup_dir) or create_backup(db_path, backup_dir, now)
    prune_backups(
        backup_dir,
        db_path,
        now,
        keep_daily=get_backup_keep_daily(),
        keep_weekly=get_backup_keep_weekly(),
        keep_monthly=get_backup_keep_monthly(),
        keep_all_hours=get_backup_keep_all_hours(),
    )
    return created


def _preserve_files(db_path: Path, backup_dir: Path, now: datetime) -> Path | None:
    """Copy the database file and its WAL sidecars into ``backup_dir`` without opening them, returning the copy."""
    sources = [db_path.with_name(db_path.name + suffix) for suffix in ("", *_SIDECAR_SUFFIXES)]
    if not any(source.exists() for source in sources):
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"{db_path.stem}-{now.strftime(_STAMP_FORMAT)}{db_path.suffix}"
    copies: list[Path] = []
    try:
        for source in sources:
            if source.exists():
                copies.append(target.with_name(target.name + source.name.removeprefix(db_path.name)))
                shutil.copy2(source, copies[-1])
    except OSError:
        for copy in copies:
            copy.unlink(missing_ok=True)
        raise
    return target


def save_transcript(tier: str, prompt: str, stdout: str) -> Path:
    """Save a dream agent's prompt and output beside the backups, prune old ones of that tier, and return the file."""
    backup_dir = get_backup_dir()
    backup_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    target = backup_dir / f"dream-{tier}-{now.strftime(_STAMP_FORMAT)}{_TRANSCRIPT_SUFFIX}"
    target.write_text(json.dumps({"type": "dream_prompt", "prompt": prompt}) + "\n" + stdout, encoding="utf-8")
    prune_backups(
        backup_dir,
        backup_dir / f"dream-{tier}{_TRANSCRIPT_SUFFIX}",
        now,
        keep_daily=get_backup_keep_daily(),
        keep_weekly=get_backup_keep_weekly(),
        keep_monthly=get_backup_keep_monthly(),
        keep_all_hours=get_backup_keep_all_hours(),
    )
    return target


def restore_backup(backup_file: Path, db_path: Path, backup_dir: Path) -> Path | None:
    """Replace the database with ``backup_file``, returning a copy of the replaced database files if there were any.

    The server MUST be stopped. Raises ``sqlite3.DatabaseError`` and leaves the database untouched
    when ``backup_file`` is not a valid SQLite database, and ``OSError`` when the replaced database
    cannot be preserved. The replaced files are copied byte for byte, so a damaged database is kept too.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    staged = db_path.with_name(db_path.name + ".restoring")
    try:
        _copy_snapshot(backup_file, staged)
        previous = _preserve_files(db_path, backup_dir, datetime.now(UTC))
        for suffix in _SIDECAR_SUFFIXES:
            db_path.with_name(db_path.name + suffix).unlink(missing_ok=True)
        staged.replace(db_path)
    finally:
        staged.unlink(missing_ok=True)
    return previous
