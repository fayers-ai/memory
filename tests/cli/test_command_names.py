"""Tests for the CLI command names and the old names they replace."""

from __future__ import annotations

import argparse
import re

import pytest

from mcp_memory import cli
from mcp_memory.commands import parser as cli_parser


def _listed_commands(*argv: str) -> list[str]:
    """Return the subcommands that `mcp-memory <argv> --help` lists."""
    parser = cli_parser.build_parser()
    for name in argv:
        parser = parser._subparsers._group_actions[0].choices[name]  # type: ignore[union-attr]
    return re.search(r"\{([^}]*)\}", parser.format_usage()).group(1).split(",")  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("argv", "handler"),
    [
        (["dev", "eval"], "_cmd_eval"),
        (["utils", "eval"], "_cmd_eval"),
        (["dev", "metrics"], "_cmd_metrics"),
        (["utils", "metrics"], "_cmd_metrics"),
        (["dev", "schema"], "_cmd_schema"),
        (["settings", "schema"], "_cmd_schema"),
        (["audit", "--all-projects"], "_cmd_audit"),
        (["utils", "audit", "--all-projects"], "_cmd_audit"),
        (["restore", "backup.db"], "_cmd_restore"),
        (["utils", "restore", "backup.db"], "_cmd_restore"),
        (["utils", "migrate-db"], "_cmd_migrate_db"),
        (["utils", "telemetry-flush"], "_cmd_telemetry_flush"),
    ],
)
def test_each_name_dispatches_to_its_handler(argv: list[str], handler: str, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[argparse.Namespace] = []
    monkeypatch.setattr(cli, handler, calls.append)
    monkeypatch.setattr(cli.sys, "argv", ["mcp-memory", *argv])

    cli.main()

    assert len(calls) == 1


def test_help_lists_only_the_public_commands() -> None:
    assert {"audit", "restore"} <= set(_listed_commands())
    assert not {"settings", "utils"} & set(_listed_commands())
    assert _listed_commands("dev") == ["eval", "metrics", "schema"]
