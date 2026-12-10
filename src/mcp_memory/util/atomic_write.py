"""Atomic JSON writes and exclusive file locks, shared by the state and status files."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import secrets


def write_json_atomic(path: Path, data: object, indent: int | None = None, *, private: bool = True) -> None:
    """Write ``data`` as JSON to ``path`` atomically (temp file + replace).

    An existing file keeps its mode, and a read-only one is refused with ``PermissionError``.
    A new file gets ``0600``, or the umask's default mode when not ``private``.
    With ``indent``, the JSON is pretty-printed and ends with a newline.
    """
    if path.exists() and not os.access(path, os.W_OK):
        msg = f"{path} is read-only"
        raise PermissionError(msg)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode if path.exists() else None
    tmp_path = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600 if private else 0o666)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=indent) + ("" if indent is None else "\n"))
        if mode is not None:
            tmp_path.chmod(mode)
        tmp_path.replace(path)
    except OSError:
        tmp_path.unlink()
        raise


@contextmanager
def locked(lock_path: Path, *, blocking: bool = True) -> Generator[bool, None, None]:
    """Hold an exclusive lock on ``lock_path`` across processes, creating it as ``0600`` and never following a link.

    Each call opens its own file, so two threads of one process also exclude each other.
    Unless ``blocking``, it does not wait for a lock held elsewhere.

    Yields:
        Whether the lock is held, which is False only when not ``blocking`` and the lock is held elsewhere.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)) as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
            return
        yield True
