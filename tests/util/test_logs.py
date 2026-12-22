"""Server log setup: size rotation, timestamps and legacy log removal."""

from collections.abc import Iterator
import logging
from pathlib import Path

import pytest

from mcp_memory import config
from mcp_memory.tool_paths import tool_dir
from mcp_memory.util import logs


@pytest.fixture(autouse=True)
def _restore_root_logger() -> Iterator[None]:
    root = logging.getLogger()
    saved, level = list(root.handlers), root.level
    yield
    for h in list(root.handlers):
        root.removeHandler(h)
        if h not in saved:
            h.close()
    for h in saved:
        root.addHandler(h)
    root.setLevel(level)


def test_writes_timestamped_lines_for_uvicorn_and_app_loggers() -> None:
    logs.setup_logging()
    logging.getLogger("uvicorn.error").warning("from uvicorn")
    logging.getLogger("mcp_memory.x").warning("from app")
    text = (config.get_state_dir() / config.LOG_NAME).read_text(encoding="utf-8")
    for msg in ("from uvicorn", "from app"):
        line = next(ln for ln in text.splitlines() if msg in ln)
        assert line[:4].isdigit()
        assert line[4] == "-"


def test_rotates_by_size() -> None:
    logs.setup_logging(max_bytes=500, backup_count=2)
    for i in range(100):
        logging.getLogger("mcp_memory.x").warning("line %d %s", i, "x" * 40)
    assert (config.get_state_dir() / f"{config.LOG_NAME}.1").exists()


def test_removes_legacy_log() -> None:
    legacy: Path = tool_dir("mcp-memory", "data") / config.LOG_NAME
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text("old", encoding="utf-8")
    logs.setup_logging()
    assert not legacy.exists()


def test_no_console_handler_stays_on_root() -> None:
    import mcp_memory.server  # ruff: ignore[unused-import]  # adds the console handler to root

    logs.setup_logging()
    extra = [h for h in logging.getLogger().handlers if not isinstance(h, logging.FileHandler)]
    assert extra == []


def test_main_logs_a_crash_with_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    from mcp_memory import server

    async def boom() -> None:
        raise RuntimeError("kaboom")

    monkeypatch.setattr(server, "_serve", boom)
    monkeypatch.setattr(server.telemetry, "report_exception", lambda *a, **k: None)
    with pytest.raises(RuntimeError):
        server.main()
    text = (config.get_state_dir() / config.LOG_NAME).read_text(encoding="utf-8")
    assert "kaboom" in text
    assert "Traceback" in text
