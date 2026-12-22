"""Tests for relocating the memory database to a new filesystem location."""

from __future__ import annotations

import argparse
import errno
import os
from pathlib import Path
import sqlite3
import subprocess

import pytest

from mcp_memory import cli
from mcp_memory.config import get_db_path, get_default_db_path
from mcp_memory.db.relocate import (
    parse_db_path_from_plist,
    parse_db_path_from_systemd,
    relocate_db,
)
from mcp_memory.storage import open_writable


def _make_db(path: Path, entities: int = 1) -> None:
    db = open_writable(path)
    for i in range(entities):
        db.entities.create("proj", [{"name": f"e{i}", "entityType": "task", "observations": ["x"]}])
    db.connection.close()


class TestRelocateDb:
    def test_moves_data_to_empty_target(self, tmp_path: Path) -> None:
        src = tmp_path / "src" / "memory.db"
        src.parent.mkdir()
        _make_db(src, 3)
        dst = tmp_path / "dst" / "memory.db"
        moved = relocate_db(src, dst)
        assert moved == 3
        assert not src.exists()
        assert open_writable(dst).projects.names() == ["proj"]

    @pytest.mark.parametrize("fsync_fails", [False, True])
    def test_moves_across_filesystems_by_copying(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fsync_fails: bool
    ) -> None:
        src, dst = tmp_path / "src" / "memory.db", tmp_path / "dst" / "memory.db"
        src.parent.mkdir()
        _make_db(src, 3)
        bystander = dst.with_name(".memory.db.tmp")
        bystander.parent.mkdir()
        bystander.write_text("not ours", encoding="utf-8")
        rename = Path.replace

        def rename_within_one_directory(path: Path, target: Path) -> Path:
            if path.parent != target.parent:
                raise OSError(errno.EXDEV, "Invalid cross-device link")
            return rename(path, target)

        monkeypatch.setattr(Path, "replace", rename_within_one_directory)
        if fsync_fails:
            monkeypatch.setattr(os, "fsync", lambda _fd: (_ for _ in ()).throw(OSError(errno.EIO, "I/O error")))
            with pytest.raises(OSError, match="I/O error"):
                relocate_db(src, dst)
            assert src.exists()
            assert list(dst.parent.iterdir()) == [bystander]
        else:
            assert relocate_db(src, dst) == 3
            assert not src.exists()
            assert sorted(dst.parent.iterdir()) == [bystander, dst]
        assert bystander.read_text(encoding="utf-8") == "not ours"

    def test_leaves_the_source_whole_when_its_wal_cannot_be_checkpointed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        src, dst = tmp_path / "src.db", tmp_path / "dst.db"
        _make_db(src, 1)
        writer = sqlite3.connect(str(src))
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("INSERT INTO projects (name) VALUES ('walproj')")
        writer.commit()
        connect = sqlite3.connect
        monkeypatch.setattr(sqlite3, "connect", lambda db, **kw: connect(db if kw else tmp_path / "other.db", **kw))
        try:
            with pytest.raises(OSError, match="still holds writes"):
                relocate_db(src, dst)
        finally:
            writer.close()
        assert not dst.exists()
        assert "walproj" in open_writable(src).projects.names()

    def test_noop_when_source_equals_target(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        _make_db(path, 1)
        assert relocate_db(path, path) == 0
        assert path.exists()

    def test_missing_source_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            relocate_db(tmp_path / "nope.db", tmp_path / "dst.db")

    def test_refuses_nonempty_target(self, tmp_path: Path) -> None:
        src = tmp_path / "src.db"
        dst = tmp_path / "dst.db"
        _make_db(src, 1)
        _make_db(dst, 1)
        with pytest.raises(ValueError, match="already contains data"):
            relocate_db(src, dst)

    def test_overwrites_empty_target(self, tmp_path: Path) -> None:
        src = tmp_path / "src.db"
        _make_db(src, 2)
        dst = tmp_path / "dst.db"
        open_writable(dst).connection.close()
        assert relocate_db(src, dst) == 2

    @pytest.mark.platform
    def test_survives_open_connection_on_source(self, tmp_path: Path) -> None:
        src = tmp_path / "src.db"
        _make_db(src, 2)
        # Hold a connection in WAL mode so checkpoint/journal-mode switch cannot fully acquire.
        holder = sqlite3.connect(str(src))
        holder.execute("PRAGMA journal_mode=WAL")
        holder.execute("SELECT 1").fetchone()
        try:
            moved = relocate_db(src, tmp_path / "dst.db")
        finally:
            holder.close()
        assert moved == 2
        assert open_writable(tmp_path / "dst.db").projects.names() == ["proj"]

    @pytest.mark.platform
    def test_moves_wal_sidecars_when_present(self, tmp_path: Path) -> None:
        src = tmp_path / "src.db"
        _make_db(src, 1)
        conn = sqlite3.connect(str(src))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("INSERT INTO projects (name) VALUES ('walproj')")
        conn.commit()
        # leave WAL uncheckpointed and the connection open
        dst = tmp_path / "dst.db"
        relocate_db(src, dst)
        conn.close()
        assert "walproj" in open_writable(dst).projects.names()

    def test_cleans_source_sidecars(self, tmp_path: Path) -> None:
        src = tmp_path / "src.db"
        _make_db(src, 1)
        Path(f"{src}-wal").write_bytes(b"")
        Path(f"{src}-shm").write_bytes(b"")
        relocate_db(src, tmp_path / "dst.db")
        assert not Path(f"{src}-wal").exists()
        assert not Path(f"{src}-shm").exists()


@pytest.fixture
def shared_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point HOME at tmp_path, with the default XDG folders and shared root and no database path set."""
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("LLM_PROMPTS_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        monkeypatch.delenv(name)
    monkeypatch.delenv("MCP_MEMORY_DB_PATH")
    return tmp_path


class TestDefaultDbPath:
    def test_ignores_env_override(self, shared_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MCP_MEMORY_DB_PATH", "/tmp/custom.db")
        assert get_db_path() == Path("/tmp/custom.db")
        assert get_default_db_path() == shared_home / ".local" / "share" / "mcp-memory" / "memory.db"

    def test_ignores_a_database_at_the_old_default_path(self, shared_home: Path) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data" / "memory.db"
        old.parent.mkdir(parents=True)
        _make_db(old)
        assert get_db_path() == get_default_db_path()

    def test_a_new_install_uses_the_data_folder(self, shared_home: Path) -> None:
        assert get_db_path() == get_default_db_path()


class TestMigrateDbCommand:
    def test_migrates_via_cli_without_service(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        src = tmp_path / "old" / "memory.db"
        src.parent.mkdir()
        _make_db(src, 2)
        target = tmp_path / "new" / "memory.db"

        monkeypatch.setattr(cli, "get_default_db_path", lambda: target)
        monkeypatch.setattr(cli, "_stop_service", lambda: False)
        monkeypatch.setattr(cli, "_server_is_running", lambda: False)

        cli._cmd_migrate_db(argparse.Namespace(source=str(src)))

        out = capsys.readouterr().out
        assert "Moved 2 entities" in out
        assert not src.exists()
        assert open_writable(target).projects.names() == ["proj"]

    def test_noop_when_already_default(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        target = tmp_path / "memory.db"
        _make_db(target, 1)
        monkeypatch.setattr(cli, "get_default_db_path", lambda: target)

        cli._cmd_migrate_db(argparse.Namespace(source=str(target)))

        assert "already at the default location" in capsys.readouterr().out
        assert target.exists()

    def test_moves_only_the_database_from_the_old_default_folder(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data"
        old.mkdir(parents=True)
        _make_db(old / "memory.db", 2)
        (old / "dream-status.json").write_text("{}", encoding="utf-8")
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: None)
        monkeypatch.setattr(cli, "_stop_service", lambda: False)
        monkeypatch.setattr(cli, "_server_is_running", lambda: False)

        cli._cmd_migrate_db(argparse.Namespace(source=str(old / "memory.db")))

        new = get_default_db_path()
        assert open_writable(new).projects.names() == ["proj"]
        assert not (old / "memory.db").exists()
        assert not (new.parent / "dream-status.json").exists()

    def test_keeps_a_database_named_by_the_env_var(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        custom = shared_home / "custom" / "memory.db"
        custom.parent.mkdir()
        _make_db(custom)
        monkeypatch.setenv("MCP_MEMORY_DB_PATH", str(custom))
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: None)

        cli._cmd_migrate_db(argparse.Namespace(source=None))

        assert "MCP_MEMORY_DB_PATH" in capsys.readouterr().out
        assert custom.exists()
        assert not get_default_db_path().exists()

    def test_refuses_while_a_server_without_a_service_is_running(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data" / "memory.db"
        old.parent.mkdir(parents=True)
        _make_db(old)
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: None)
        monkeypatch.setattr(cli, "_stop_service", lambda: False)
        monkeypatch.setattr(cli, "_server_is_running", lambda: True)

        with pytest.raises(SystemExit):
            cli._cmd_migrate_db(argparse.Namespace(source=str(old)))

        assert old.exists()

    def test_restarts_the_service_on_the_old_database_when_the_move_fails(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data" / "memory.db"
        old.parent.mkdir(parents=True)
        _make_db(old)
        _make_db(get_default_db_path())
        restarted: list[str] = []
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: str(old))
        monkeypatch.setattr(cli, "_stop_service", lambda: True)
        monkeypatch.setattr(cli, "_server_is_running", lambda: False)
        monkeypatch.setattr(cli, "_cmd_setup_service", lambda args: restarted.append(args.db_path))

        with pytest.raises(SystemExit):
            cli._cmd_migrate_db(argparse.Namespace(source=None))

        assert restarted == [str(old.resolve())]
        assert old.exists()

    def test_refuses_while_a_server_still_runs_after_the_service_stops(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data" / "memory.db"
        old.parent.mkdir(parents=True)
        _make_db(old)
        restarted: list[str] = []
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: str(old))
        monkeypatch.setattr(cli, "_stop_service", lambda: True)
        monkeypatch.setattr(cli, "_server_is_running", lambda: True)
        monkeypatch.setattr(cli, "_cmd_setup_service", lambda args: restarted.append(args.db_path))

        with pytest.raises(SystemExit):
            cli._cmd_migrate_db(argparse.Namespace(source=None))

        assert restarted == [str(old.resolve())]
        assert old.exists()
        assert not get_default_db_path().exists()

    @pytest.mark.parametrize(
        ("system", "euid", "tty", "stop"),
        [
            ("Linux", 0, False, ["systemctl", "stop", "mcp-memory.service"]),
            ("Linux", 1000, False, ["sudo", "-n", "systemctl", "stop", "mcp-memory.service"]),
            ("Linux", 1000, True, ["sudo", "systemctl", "stop", "mcp-memory.service"]),
            ("Darwin", 1000, False, ["launchctl", "bootout", f"gui/1000/{cli._LAUNCHD_LABEL}"]),
        ],
    )
    def test_leaves_the_database_when_the_service_stop_fails(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch, system: str, euid: int, tty: bool, stop: list[str]
    ) -> None:
        old = shared_home / ".local" / "share" / "llm-prompts" / "mcp-memory" / "data" / "memory.db"
        old.parent.mkdir(parents=True)
        _make_db(old)
        unit, plist = shared_home / "mcp-memory.service", shared_home / "com.mcp-memory.plist"
        (unit if system == "Linux" else plist).write_text(f"MCP_MEMORY_DB_PATH={old}\n", encoding="utf-8")
        calls: list[list[str]] = []
        monkeypatch.setattr(cli, "_SYSTEMD_UNIT", unit)
        monkeypatch.setattr(cli, "_launchd_plist", lambda: plist)
        monkeypatch.setattr(cli, "_detect_service_db_path", lambda: str(old))
        monkeypatch.setattr(cli.platform, "system", lambda: system)
        monkeypatch.setattr(cli.os, "geteuid", lambda: euid)
        monkeypatch.setattr(cli.os, "getuid", lambda: euid)
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: tty)
        monkeypatch.setattr(cli, "_server_is_running", lambda: True)
        monkeypatch.setattr(
            cli.subprocess,
            "run",
            lambda argv, **_: calls.append(argv) or subprocess.CompletedProcess(argv, 1 if argv == stop else 0),
        )

        with pytest.raises(SystemExit, match="could not stop"):
            cli._cmd_migrate_db(argparse.Namespace(source=None))

        assert stop in [c[: len(stop)] for c in calls]
        assert old.exists()
        assert not get_default_db_path().exists()

    @pytest.mark.parametrize(
        ("stop_status", "print_status", "exits"), [(1, 113, False), (1, 1, True), (-9, 0, True), (-9, 113, False)]
    )
    def test_a_failed_stop_exits_unless_launchd_reports_the_service_not_loaded(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stop_status: int, print_status: int, exits: bool
    ) -> None:
        plist = tmp_path / "com.mcp-memory.plist"
        plist.write_text("<plist/>", encoding="utf-8")
        monkeypatch.setattr(cli, "_launchd_plist", lambda: plist)
        monkeypatch.setattr(cli.platform, "system", lambda: "Darwin")
        status = {"bootout": stop_status, "print": print_status}
        monkeypatch.setattr(cli.subprocess, "run", lambda argv, **_: subprocess.CompletedProcess(argv, status[argv[1]]))

        if exits:
            with pytest.raises(SystemExit, match="could not stop"):
                cli._stop_service()
        else:
            assert cli._stop_service() is True

    @pytest.mark.parametrize(("service_port", "probed_port"), [(None, "4123"), ("4555", "4555")])
    def test_probes_the_local_port_not_a_remote_url(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch, service_port: str | None, probed_port: str
    ) -> None:
        probed: list[str | None] = []
        monkeypatch.setenv("MCP_MEMORY_URL", "http://remote.example:9/mcp")
        monkeypatch.setattr(cli, "resolve_port", lambda: "4123")
        monkeypatch.setattr(cli, "detect_service_port", lambda: service_port)
        monkeypatch.setattr(cli, "is_server_reachable", lambda _t, url=None: probed.append(url) or False)

        assert cli._server_is_running() is False
        assert probed == [f"http://localhost:{probed_port}"]

    @pytest.mark.parametrize("url", ["http://localhost:9000", "http://127.0.0.1:9000/mcp/"])
    def test_probes_a_local_memory_url_in_any_form(
        self, shared_home: Path, monkeypatch: pytest.MonkeyPatch, url: str
    ) -> None:
        probed: list[str | None] = []
        monkeypatch.setenv("MCP_MEMORY_URL", url)
        monkeypatch.setattr(cli, "is_server_reachable", lambda _t, url=None: probed.append(url) or False)

        assert cli._server_is_running() is False
        assert probed == [None]


class TestParseServiceConfig:
    def test_parse_plist(self) -> None:
        content = "<key>MCP_MEMORY_DB_PATH</key>\n        <string>/Users/x/.memory/memory.db</string>"
        assert parse_db_path_from_plist(content) == "/Users/x/.memory/memory.db"

    def test_parse_plist_missing(self) -> None:
        assert parse_db_path_from_plist("<plist></plist>") is None

    def test_parse_systemd(self) -> None:
        content = "[Service]\nEnvironment=MCP_MEMORY_DB_PATH=/home/x/.memory/memory.db\n"
        assert parse_db_path_from_systemd(content) == "/home/x/.memory/memory.db"

    def test_parse_systemd_missing(self) -> None:
        assert parse_db_path_from_systemd("[Service]\nExecStart=/bin/mcp-memory\n") is None
