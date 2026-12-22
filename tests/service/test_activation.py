"""Tests for adopting sockets that the service manager already opened."""

from __future__ import annotations

import os
import socket

from mcp_memory import cli
from mcp_memory.svc import units
from mcp_memory.util import activation


def _listener() -> socket.socket:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen()
    return sock


def test_adopts_systemd_socket() -> None:
    original = _listener()
    fd = os.dup(original.fileno())
    env = {"LISTEN_PID": str(os.getpid()), "LISTEN_FDS": "1"}

    adopted = activation.inherited_sockets(env, first_fd=fd, system="Linux")

    assert [s.getsockname() for s in adopted] == [original.getsockname()]
    assert "LISTEN_FDS" not in env
    for sock in (*adopted, original):
        sock.close()


def test_ignores_sockets_meant_for_another_process() -> None:
    env = {"LISTEN_PID": str(os.getpid() + 1), "LISTEN_FDS": "1"}
    assert activation.inherited_sockets(env, first_fd=3, system="Linux") == []


def test_no_sockets_without_activation() -> None:
    assert activation.inherited_sockets({}, system="Linux") == []
    assert activation.inherited_sockets({}, system="Darwin", launch=list) == []


def test_adopts_launchd_sockets() -> None:
    original = _listener()
    fd = os.dup(original.fileno())

    adopted = activation.inherited_sockets({}, system="Darwin", launch=lambda: [fd])

    assert [s.getsockname() for s in adopted] == [original.getsockname()]
    for sock in (*adopted, original):
        sock.close()


def test_systemd_socket_unit_listens_on_the_port() -> None:
    spec = cli._memory_spec("3123", cli.Path("/tmp/m.db"))
    unit = units.render_socket(spec.description, spec.port)
    assert "ListenStream=127.0.0.1:3123\n" in unit
    assert "WantedBy=sockets.target\n" in unit


def test_launchd_plist_declares_the_socket() -> None:
    spec = cli._memory_spec("3123", cli.Path("/tmp/m.db"))
    plist = cli._render_plist(spec, binary="/bin/mcp-memory")
    assert "<key>Sockets</key>" in plist
    assert "<key>SockServiceName</key>\n" in plist.replace("                ", "")
    assert "<string>3123</string>" in plist


def _linux(monkeypatch, tmp_path):
    import subprocess

    unit = tmp_path / "mcp-memory.service"
    unit.write_text("[Service]\n", encoding="utf-8")
    unit.with_suffix(".socket").write_text("[Socket]\n", encoding="utf-8")
    monkeypatch.setattr(cli, "_SYSTEMD_UNIT", unit)
    monkeypatch.setattr(cli.platform, "system", lambda: "Linux")
    monkeypatch.setattr(cli.os, "geteuid", lambda: 0)
    calls: list[list[str]] = []

    def fake_run(cmd, **_kw):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 3 if "is-active" in cmd else 0)

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    return unit, calls


def test_setup_writes_and_enables_the_socket(monkeypatch, tmp_path) -> None:
    unit, calls = _linux(monkeypatch, tmp_path)
    unit.unlink()
    monkeypatch.setenv("HOME", str(tmp_path))
    cli._setup_systemd(cli._memory_spec("3000", tmp_path / "m.db"), "/bin/mcp-memory")
    flat = [" ".join(c) for c in calls]
    assert any(c.startswith("sudo tee") and c.endswith("mcp-memory.socket") for c in flat)
    assert "sudo systemctl enable --now mcp-memory.socket" in flat
    order = [
        flat.index("sudo systemctl stop mcp-memory.service"),
        flat.index("sudo systemctl restart mcp-memory.socket"),
        flat.index("sudo systemctl enable --now mcp-memory.service"),
    ]
    assert order == sorted(order)


def test_stop_stops_the_socket_before_the_service(monkeypatch, tmp_path) -> None:
    _, calls = _linux(monkeypatch, tmp_path)
    assert cli._stop_service() is True
    flat = [" ".join(c) for c in calls]
    assert flat.index("systemctl stop mcp-memory.socket") < flat.index("systemctl stop mcp-memory.service")


def test_remove_deletes_the_socket_unit(monkeypatch, tmp_path) -> None:
    unit, calls = _linux(monkeypatch, tmp_path)
    assert cli._remove_service() is True
    flat = [" ".join(c) for c in calls]
    assert "sudo systemctl disable mcp-memory.socket" in flat
    assert f"sudo rm -f {unit.with_suffix('.socket')}" in flat
