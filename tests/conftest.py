"""Fixtures shared across the whole test suite."""

from __future__ import annotations

from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
from typing import TYPE_CHECKING, Any

from cline_hooks.core import state as hook_state
import pytest
from starlette.testclient import TestClient

from mcp_memory import cli, config, server
from mcp_memory.curation import github_issues
from mcp_memory.settings.tables import FLAT_KEYS
from mcp_memory.storage import bootstrap, open_writable
from mcp_memory.storage.connection import Connection
from mcp_memory.usage import eval as ranking_eval
from mcp_memory.web import api_client

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from mcp_memory.storage import Storage


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Make the real stdout and stderr blocking again before the summary.

    A node process sharing the pipe in a parallel `just ci` can leave it non-blocking.
    """
    capture = session.config.pluginmanager.getplugin("capturemanager")
    with capture.global_and_fixture_disabled() if capture else nullcontext():
        for fd in (1, 2):
            os.set_blocking(fd, True)


@pytest.fixture(scope="session")
def _migrated_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build one fully migrated empty database per worker."""
    path = tmp_path_factory.mktemp("template") / "template.db"
    raw = open_writable(path).connection.raw
    raw.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    raw.close()
    return path


@pytest.fixture(autouse=True)
def _copy_migrated_template(_migrated_template: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Seed each new database that open_writable creates from the migrated template, so it skips the migrations."""

    class TemplateConnection(Connection):
        @classmethod
        def open_writable(cls, path: str | Path) -> Connection:
            if str(path) != ":memory:" and not Path(path).exists():
                shutil.copyfile(_migrated_template, path)
            return Connection.open_writable(path)

    monkeypatch.setattr(bootstrap, "Connection", TemplateConnection)


@pytest.fixture
def server_db(tmp_path: Path) -> Iterator[Storage]:
    """Point the server's module-level db singleton at a fresh database."""
    manager = open_writable(tmp_path / "server.db")
    original, original_usage = server._db, server._usage
    server._db, server._usage = manager, None
    yield manager
    server._db, server._usage = original, original_usage


@pytest.fixture(autouse=True)
def _isolate_db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the config-resolved database and its on-disk markers at a per-test directory."""
    monkeypatch.setenv("MCP_MEMORY_DB_PATH", str(tmp_path / "memory.db"))


@pytest.fixture(autouse=True)
def _isolate_tool_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the shared root and the XDG homes at a per-test directory, so config and state never leak between tests."""
    monkeypatch.setenv("LLM_PROMPTS_HOME", str(tmp_path / "llm-prompts"))
    for kind in ("CONFIG", "DATA", "STATE", "CACHE"):
        monkeypatch.setenv(f"XDG_{kind}_HOME", str(tmp_path / "xdg" / kind.lower()))


@pytest.fixture
def settings() -> Callable[..., None]:
    """Return a function that writes its keyword arguments to the config file, merged with earlier calls.

    A setting's flat name in ``FLAT_KEYS`` writes its table key.
    """
    values: dict[str, Any] = {}

    def write(**updates: Any) -> None:
        values.update(updates)
        path = config.get_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"{'.'.join(FLAT_KEYS.get(key, (key,)))} = {json.dumps(value)}\n" for key, value in values.items()]
        path.write_text("".join(lines), encoding="utf-8")

    return write


@pytest.fixture(autouse=True)
def _isolate_service_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the installed-service files at a per-test directory, so no test reads or stops the real service."""
    for module in (cli, config):
        monkeypatch.setattr(module, "_launchd_plist", lambda: tmp_path / "service" / "com.mcp-memory.plist")
        monkeypatch.setattr(module, "_SYSTEMD_UNIT", tmp_path / "service" / "mcp-memory.service")


@pytest.fixture(autouse=True)
def _isolate_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    """Answer every gh call with nothing, so no test reads a real GitHub issue."""
    monkeypatch.setattr(github_issues, "_gh", lambda *_: "")


@pytest.fixture(autouse=True)
def _isolate_hook_context(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Start each test with no hook context and keep its context anchors in a per-test directory."""
    monkeypatch.setattr(hook_state, "_anchors_dir", lambda: tmp_path / "context-anchors")
    monkeypatch.setattr(hook_state, "_context", hook_state._HookContext())


class FakeApi:
    """Stands in for api_client.call: records (op, args) and answers from ``results``; unlisted ops are unreachable."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any] | None]] = []
        self.results: dict[str, Any] = {}

    def __call__(self, op: str, args: dict[str, Any] | None = None, *, timeout: float = 0) -> Any:
        self.calls.append((op, args))
        if op not in self.results:
            raise api_client.ApiError("mcp-memory server is not reachable at test")
        result = self.results[op]
        if isinstance(result, Exception):
            raise result
        return result(args) if callable(result) else result


@pytest.fixture(autouse=True)
def api(monkeypatch: pytest.MonkeyPatch) -> FakeApi:
    """Replace the server call in every test, so none reaches a real server."""
    fake = FakeApi()
    monkeypatch.setattr(api_client, "call", fake)
    return fake


@pytest.fixture
def live_server(monkeypatch: pytest.MonkeyPatch) -> None:
    """Send server calls to the real /api handlers, over the per-test database."""
    monkeypatch.setattr(server, "_db", None)
    ranking_eval.clear_cache()
    client = TestClient(server.build_http_app(server.mcp))

    def call(op: str, args: dict[str, Any] | None = None, *, timeout: float = 0) -> Any:
        response = client.post(f"/api/call/{op}", json=args or {})
        if response.is_error:
            raise api_client.ApiError(response.json()["error"])
        return response.json()

    monkeypatch.setattr(api_client, "call", call)


@pytest.fixture(autouse=True)
def _opt_out_of_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests from sending real telemetry."""
    monkeypatch.setenv("LLM_PROMPTS_NO_TELEMETRY", "1")


@pytest.fixture
def surface_store(live_server: None, store: Storage, monkeypatch: pytest.MonkeyPatch) -> Storage:
    """Serve one strong surface match, task/visualise-rebuild, among 20 filler tasks over the real /api handlers."""
    monkeypatch.setattr(server, "_db", store)
    fillers = [{"name": f"task/filler-{index}", "entityType": "task", "observations": ["chore"]} for index in range(20)]
    target = {
        "name": "task/visualise-rebuild",
        "entityType": "task",
        "status": "in-progress",
        "observations": ["Rebuild the visualiser."],
    }
    store.entities.create("proj", [*fillers, target])
    return store


@pytest.fixture
def store(tmp_path: Path) -> Storage:
    """Create a fresh store-backed database for each test."""
    return open_writable(tmp_path / "test.db")
