"""Argument parser of the mcp-memory CLI."""

from __future__ import annotations

import argparse
from importlib.metadata import version
from typing import TYPE_CHECKING

from mcp_memory.commands import frontends
from mcp_memory.config import _DEFAULT_PORT, get_db_path, get_surfaced_retention_days, resolve_port

if TYPE_CHECKING:
    from collections.abc import Collection


def _list_public_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser], hidden: Collection[str]) -> None:
    """List the subcommands in the usage, leaving out the hidden ones."""
    sub.metavar = "{" + ",".join(name for name in sub.choices if name not in hidden) + "}"


def _add_eval_args(evaluate_cmd: argparse.ArgumentParser) -> None:
    """Add the flags of the ranking-quality eval command."""
    evaluate_cmd.add_argument(
        "--k",
        type=int,
        default=10,
        help="Rank cutoff for precision@k (default: 10)",
    )
    retention_days = get_surfaced_retention_days()
    retention_note = (
        "telemetry is never pruned, so this reaches back to the oldest recorded retrieval"
        if retention_days < 0
        else f"telemetry is pruned after ~{retention_days} days, so this cannot reach further back"
    )
    evaluate_cmd.add_argument(
        "--since",
        default=None,
        help=(
            "Only score retrievals surfaced on or after this point (relative "
            f"'30m'/'1h'/'7d'/'2w'/'3mo' or ISO date); {retention_note}"
        ),
    )
    evaluate_cmd.add_argument(
        "--min-content-tokens",
        type=int,
        default=0,
        help=(
            "Exclude queries with fewer whitespace-separated tokens than this (e.g. the "
            "single word 'task') from the labelled set (default: 0, no filtering)"
        ),
    )


def _add_metrics_args(metrics_cmd: argparse.ArgumentParser) -> None:
    """Add the flags of the usage metrics command."""
    metrics_cmd.add_argument(
        "--since",
        default=None,
        help=("Only include calls on or after this instant (relative '30m'/'1h'/'7d'/'2w'/'3mo' or ISO date)."),
    )


def _add_dev_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the `dev` command group of commands for developing mcp-memory."""
    dev_sub = sub.add_parser("dev", help="Commands for developing mcp-memory").add_subparsers(
        dest="dev_command", required=True
    )
    _add_eval_args(
        dev_sub.add_parser("eval", help="Report search-ranking quality over recorded retrieval telemetry (read-only)")
    )
    _add_metrics_args(
        dev_sub.add_parser("metrics", help="Report per-tool usage metrics (byte-size proxies and option frequency).")
    )
    dev_sub.add_parser("schema", help="Print the JSON schema of the config file settings")


def _add_audit_args(audit: argparse.ArgumentParser) -> None:
    """Add the flags of the graph hygiene audit command."""
    scope = audit.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project", help="Audit a single project scope")
    scope.add_argument("--all-projects", action="store_true", help="Audit every project scope")
    audit.add_argument(
        "--propose-plan",
        action="store_true",
        help="Emit a structured plan of tool calls to fix findings, instead of the raw report",
    )
    audit.add_argument(
        "--apply",
        action="store_true",
        help="Implies --propose-plan: first apply the safe (needs_review false) steps and archive stale entities",
    )


def _add_utils_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the hidden `utils` command group of maintenance commands that other tools run."""
    utils_sub = sub.add_parser("utils").add_subparsers(dest="utils_command", required=True)

    migrate = utils_sub.add_parser(
        "migrate-db",
        help="Move the database to the default location and repoint the service",
    )
    migrate.add_argument(
        "--source",
        default=None,
        help="Source database path (default: auto-detected from the installed service)",
    )

    utils_sub.add_parser("telemetry-flush", help="Send the running server's pending usage telemetry now")
    utils_sub.add_parser("restore").add_argument("backup_file")
    _add_audit_args(utils_sub.add_parser("audit"))
    _add_eval_args(utils_sub.add_parser("eval"))
    _add_metrics_args(utils_sub.add_parser("metrics"))
    _list_public_commands(utils_sub, hidden=("restore", "audit", "eval", "metrics"))


def build_parser(prog: str = "fai-memory") -> argparse.ArgumentParser:
    """Build the CLI argument parser, named as the command run."""
    parser = argparse.ArgumentParser(prog=prog, description="MCP memory server")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('mcp-memory')}")
    sub = parser.add_subparsers(dest="command")

    setup = sub.add_parser("setup-service", help="Install as a persistent background service")
    setup.add_argument(
        "--port",
        default=resolve_port(),
        help=(
            "HTTP port (default: MCP_MEMORY_PORT, else port in the config file,"
            f" else the installed service's port, else {_DEFAULT_PORT})"
        ),
    )
    setup.add_argument(
        "--db-path",
        default=str(get_db_path()),
        help=(
            "Database path (default: MCP_MEMORY_DB_PATH, else db_path in the config file,"
            " else memory.db in the data folder)"
        ),
    )

    sub.add_parser("restart", help="Restart the running background service")

    dream = sub.add_parser(
        "dream",
        help="Run a dream pass now on the running server, or a heavy dream with you on a terminal",
    )
    dream.add_argument(
        "tier", choices=["light", "heavy", "due"], help="Dream tier to run, or due: the tier the server says is due"
    )
    dream.add_argument(
        "--client",
        action="store_true",
        help="Run the pass's agent on this machine against the server at url. A due pass always does",
    )
    dream.add_argument("--detach", action="store_true", help="Start the pass and return without following it")
    dream.add_argument("--wait", action="store_true", help=argparse.SUPPRESS)

    _add_audit_args(sub.add_parser("audit", help="Report structural memory-graph hygiene issues as JSON (read-only)"))
    sub.add_parser("restore", help="Replace the local database with a backup (server must be stopped)").add_argument(
        "backup_file"
    )

    _add_utils_parser(sub)
    _add_dev_parser(sub)
    sub.add_parser("settings").add_subparsers(dest="settings_command", required=True).add_parser("schema")

    embed_cmd = sub.add_parser("embed", help="Embed entities for semantic search (needs the semantic extra)")
    embed_cmd.add_argument("--model", default=None, help="fastembed model name (default: BAAI/bge-small-en-v1.5)")

    export_cmd = sub.add_parser("export", help="Export the entire memory database to a JSON file")
    export_cmd.add_argument("output_path")

    import_cmd = sub.add_parser("import", help="Merge selected projects from a JSON export into the local database")
    import_cmd.add_argument("input_path")
    import_cmd.add_argument(
        "--project",
        default=None,
        help="Comma-separated project names to import (omit to list available projects)",
    )
    import_cmd.add_argument("--dry-run", action="store_true")

    install = sub.add_parser("install", help="Patch agent config with memory MCP server")
    install.add_argument(
        "target",
        choices=["kiro", "claude-code", "codex", "antigravity", "pi", "opencode"],
        help="Agent to install for.",
    )
    install.add_argument(
        "agent_config",
        nargs="?",
        help="Path to the Kiro agent JSON file to patch (required for kiro).",
    )
    teardown = sub.add_parser(
        "teardown", help="Remove the background service and the memory MCP server from agent config (keeps data)"
    )
    teardown.add_argument(
        "--kiro-agent-config",
        action="append",
        default=[],
        help="Path to a Kiro agent JSON file to remove the server from. Repeat for several.",
    )
    teardown.add_argument(
        "--agent",
        action="append",
        choices=sorted({"copilot", *(frontend.name for frontend in frontends.mcp_frontends())}),
        help="Only remove the server from this agent's config. Repeat for several. Default: every agent.",
    )
    teardown.add_argument("--keep-service", action="store_true", help="Leave the background service installed.")

    uninstall = sub.add_parser("uninstall")
    uninstall.add_argument("target", choices=["copilot"], help="Agent to uninstall from.")
    uninstall.add_argument(
        "--mcp-config",
        default=None,
        help=(
            "Path to VS Code mcp.json "
            "(default: current-OS VS Code user config path (Linux/XDG/macOS); "
            "else WSL Windows fallback under /mnt/c/Users)"
        ),
    )

    _list_public_commands(sub, hidden=("settings", "utils", "uninstall"))
    return parser
