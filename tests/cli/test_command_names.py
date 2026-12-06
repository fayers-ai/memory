"""Tests for the CLI command names and the old names they replace."""

from __future__ import annotations

import argparse
import re

import pytest

from mcp_memory import cli
from mcp_memory.commands import parser as cli_parser


def _help_command_names(capsys: pytest.CaptureFixture[str], *argv: str) -> set[str]:
    """Return every subcommand name that `mcp-memory <argv> --help` prints, in its choices or its command lines."""
    with pytest.raises(SystemExit):
        cli_parser.build_parser().parse_args([*argv, "--help"])
    out = capsys.readouterr().out
    choices = {name for group in re.findall(r"\{([^}]*)\}", out) for name in group.split(",")}
    return choices | set(re.findall(r"^ {4}(\S+)", out, re.MULTILINE))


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
        (["teardown", "--agent", "copilot"], "_cmd_teardown"),
        (["uninstall", "copilot"], "_cmd_uninstall_copilot"),
    ],
)
def test_each_name_dispatches_to_its_handler(argv: list[str], handler: str, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[argparse.Namespace] = []
    monkeypatch.setattr(cli, handler, calls.append)
    monkeypatch.setattr(cli.sys, "argv", ["mcp-memory", *argv])

    cli.main()

    assert len(calls) == 1


@pytest.mark.parametrize(
    ("argv", "listed", "hidden"),
    [
        ((), {"audit", "restore", "dev", "teardown"}, {"settings", "utils", "uninstall"}),
        (("dev",), {"eval", "metrics", "schema"}, set()),
        (("utils",), {"migrate-db", "telemetry-flush"}, {"audit", "restore", "eval", "metrics"}),
    ],
)
def test_help_lists_only_the_public_commands(
    argv: tuple[str, ...], listed: set[str], hidden: set[str], capsys: pytest.CaptureFixture[str]
) -> None:
    names = _help_command_names(capsys, *argv)

    assert listed <= names
    assert not hidden & names
