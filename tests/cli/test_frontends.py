from __future__ import annotations

import json
from typing import TYPE_CHECKING, ClassVar

from fai_core.kinds.frontend.enums import FileFormat
from fai_core.kinds.frontend.frontend import Frontend, McpConfig

from mcp_memory import cli
from mcp_memory.commands import (
    frontends,
    parser as cli_parser,
)

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


class _Newcomer(Frontend):
    name = "newcomer"
    display_name = "Newcomer"
    rules_label = "Newcomer rules"
    base_path = ".newcomer"
    mcp_config: ClassVar[McpConfig | None] = McpConfig("mcp.json", FileFormat.JSON, ("servers",))


def test_teardown_handles_a_frontend_added_in_core_without_an_edit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli.Path, "home", classmethod(lambda _cls: tmp_path))
    monkeypatch.setattr(cli.shutil, "which", lambda _name: None)
    monkeypatch.setattr(cli, "_launchd_plist", lambda: tmp_path / "plist")
    monkeypatch.setattr(cli, "_SYSTEMD_UNIT", tmp_path / "unit")
    monkeypatch.setattr(frontends, "mcp_frontends", lambda: (_Newcomer,))
    config = tmp_path / ".newcomer" / "mcp.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"servers": {"memory": {"url": "http://127.0.0.1:3000/mcp"}}}))

    cli._cmd_teardown(cli_parser.build_parser().parse_args(["teardown", "--agent", "newcomer"]))

    assert json.loads(config.read_text()) == {"servers": {}}


def test_install_handles_a_frontend_added_in_core_without_an_edit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli.Path, "home", classmethod(lambda _cls: tmp_path))
    monkeypatch.setattr(cli, "_remove_legacy_agent_service", lambda: None)
    monkeypatch.setattr(frontends, "mcp_frontends", lambda: (_Newcomer,))

    cli._cmd_install(cli_parser.build_parser().parse_args(["install", "newcomer"]), cli_parser.build_parser())

    config = json.loads((tmp_path / ".newcomer" / "mcp.json").read_text())
    assert "memory" in config["servers"]
