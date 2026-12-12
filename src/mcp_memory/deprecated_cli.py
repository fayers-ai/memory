"""Entry point of the deprecated mcp-memory command."""

import sys


def deprecated_main() -> None:
    """Warn that mcp-memory is renamed, then run the CLI as mcp-memory."""
    from . import cli  # ruff: ignore[import-outside-top-level]

    sys.stderr.write("warning: mcp-memory is deprecated. Use fai-memory instead.\n")
    cli.main("mcp-memory")
