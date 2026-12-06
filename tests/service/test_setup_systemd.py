"""Tests for installing the systemd service."""

from __future__ import annotations

import subprocess

import pytest

from mcp_memory import cli

_NO_TTY = subprocess.CalledProcessError(1, ["sudo", "tee", "UNIT"], stderr=b"sudo: a terminal is required\n")
_NO_RELOAD = subprocess.CalledProcessError(1, ["sudo", "systemctl", "daemon-reload"])
_NO_SUDO = FileNotFoundError(2, "No such file or directory", "sudo")


@pytest.mark.parametrize(
    ("fail_at", "error", "message"),
    [
        (0, _NO_TTY, "Error: sudo tee UNIT failed. sudo: a terminal is required"),
        (1, _NO_RELOAD, "Error: sudo systemctl daemon-reload failed."),
        (0, _NO_SUDO, "Error: could not run sudo: [Errno 2] No such file or directory: 'sudo'"),
    ],
)
def test_reports_failed_sudo_step_without_traceback(
    tmp_path: cli.Path, monkeypatch: pytest.MonkeyPatch, fail_at: int, error: Exception, message: str
) -> None:
    monkeypatch.setattr(cli, "_SYSTEMD_UNIT", tmp_path / "mcp-memory.service")
    monkeypatch.setenv("HOME", str(tmp_path))
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_kw: object) -> None:
        calls.append(cmd)
        if len(calls) > fail_at:
            raise error

    monkeypatch.setattr(cli.subprocess, "run", fake_run)

    with pytest.raises(SystemExit) as exc_info:
        cli._setup_systemd(cli._memory_spec("3000", tmp_path / "m.db"), "/bin/mcp-memory")

    assert exc_info.value.code == message
    assert len(calls) == fail_at + 1
