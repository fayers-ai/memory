"""Tests for the CLI command names and the old names they replace."""

from __future__ import annotations

import argparse
import re

import pytest

from mcp_memory import cli, deprecated_cli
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


def test_console_scripts_name_fai_memory_and_the_deprecated_alias():
    from pathlib import Path
    import tomllib

    scripts = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert scripts["fai-memory"] == "mcp_memory.cli:main"
    assert scripts["mcp-memory"] == "mcp_memory.deprecated_cli:deprecated_main"


def test_help_and_version_name_the_command_run(capsys: pytest.CaptureFixture[str]):
    for prog in ("fai-memory", "mcp-memory"):
        with pytest.raises(SystemExit):
            cli_parser.build_parser(prog).parse_args(["--version"])
        assert capsys.readouterr().out.startswith(f"{prog} ")
    with pytest.raises(SystemExit):
        cli_parser.build_parser().parse_args(["--help"])
    assert "usage: fai-memory" in capsys.readouterr().out


def test_deprecated_main_warns_and_runs_as_mcp_memory(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    seen: list[str] = []
    monkeypatch.setattr(cli, "main", lambda prog="fai-memory": seen.append(prog))
    deprecated_cli.deprecated_main()
    assert seen == ["mcp-memory"]
    assert "mcp-memory is deprecated. Use fai-memory instead." in capsys.readouterr().err
