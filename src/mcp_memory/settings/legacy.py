"""The settings that removed environment variables and old flat keys name, and moving them into the config file."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tomllib

from pydantic import TypeAdapter, ValidationError
import tomlkit

from mcp_memory.config import _ENV_PREFIX, _ENV_SETTINGS, Settings, get_config_path

from .tables import FLAT_KEYS, TABLES

logger = logging.getLogger(__name__)


def _file_only_setting(env_name: str) -> str | None:
    """Return the flat name of the setting a removed ``MCP_MEMORY_<NAME>`` or ``MCP_<NAME>`` variable named, if any."""
    file_only = (Settings.model_fields.keys() - TABLES.keys() | FLAT_KEYS.keys()) - _ENV_SETTINGS
    for prefix in (_ENV_PREFIX, "MCP_"):
        if env_name.startswith(prefix) and (name := env_name[len(prefix) :].lower()) in file_only:
            return name
    return None


def unread_env_names() -> list[str]:
    """Return the set environment variables that name a setting now read only from the config file."""
    return sorted(name for name in os.environ if _file_only_setting(name))


def unread_setting_warnings() -> list[str]:
    """Return warnings naming the variables that name a file-only setting, and the file's flat keys and non-tables."""
    path = get_config_path()
    values = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    flat = sorted(FLAT_KEYS.keys() & values)
    warnings = [f"Ignored {', '.join(names)}: set them in {path} instead"] if (names := unread_env_names()) else []
    not_tables = sorted(name for name in TABLES.keys() & values if not isinstance(values[name], dict))
    warnings += [f"Ignored {name} in {path}: it is not a table" for name in not_tables]
    moved = ", ".join(f"{name} is now {'.'.join(FLAT_KEYS[name])}" for name in flat)
    return warnings + ([f"Deprecated keys in {path}: {moved}"] if flat else [])


def adopt_env_settings(env: dict[str, str]) -> list[str]:
    """Write the settings that removed variables in ``env`` set to the config file, unless the file sets them.

    A comma-separated value becomes a list for a list setting. A value that is not valid is left out.

    Returns:
        The names of the variables written to the file.
    """
    path = get_config_path()
    doc = tomlkit.parse(path.read_text(encoding="utf-8")) if path.exists() else tomlkit.document()
    adopted = []
    for env_name, raw in sorted(env.items()):
        name = _file_only_setting(env_name)
        if name is None or name in doc:
            continue
        table, key = FLAT_KEYS.get(name, ("", name))
        target = doc.get(table, {}) if table else doc
        if not isinstance(target, dict):
            logger.warning("Skipped %s: %s in %s is not a table", env_name, table, path)
            continue
        if key in target:
            continue
        field = (TABLES[table] if table else Settings).model_fields[key]
        value: object = (
            [part.strip() for part in raw.split(",") if part.strip()] if field.annotation == list[str] else raw
        )
        try:
            parsed = TypeAdapter[object](field.annotation or str).validate_python(value)
        except ValidationError:
            continue
        adopted.append(env_name)
        target = doc.setdefault(table, tomlkit.table()) if table else doc
        target[key] = str(parsed) if isinstance(parsed, Path) else parsed
    if adopted:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(tomlkit.dumps(doc), encoding="utf-8")
    return adopted
