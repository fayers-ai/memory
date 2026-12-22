"""Server log: a size-rotated file in the state folder with timestamped lines."""

import logging
from logging.handlers import RotatingFileHandler

from mcp_memory.config import LOG_NAME, get_state_dir
from mcp_memory.tool_paths import tool_dir

_MAX_BYTES = 5 * 1024 * 1024
_BACKUP_COUNT = 3
_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(max_bytes: int = _MAX_BYTES, backup_count: int = _BACKUP_COUNT) -> None:
    """Log to the rotated file, not the console, and remove the legacy log."""
    state_dir = get_state_dir()
    state_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(state_dir / LOG_NAME, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
    handler.setFormatter(logging.Formatter(_FORMAT))
    root = logging.getLogger()
    for existing in list(root.handlers):
        root.removeHandler(existing)
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    (tool_dir("mcp-memory", "data") / LOG_NAME).unlink(missing_ok=True)
