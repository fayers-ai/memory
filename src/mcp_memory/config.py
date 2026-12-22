"""Shared configuration for the mcp-memory package."""

from __future__ import annotations

from enum import StrEnum
import importlib
import os
from pathlib import Path
import re
import socket
import tomllib
from typing import TYPE_CHECKING, Annotated, Any
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    EnvSettingsSource,
    NoDecode,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from .settings.tables import (
    FLAT_KEYS,
    TABLES,
    BackupSettings,
    DreamSettings,
    MetricsSettings,
    PurgeSettings,
    ToolsSettings,
)
from .tool_paths import tool_dir

if TYPE_CHECKING:
    from pydantic.fields import FieldInfo

_TOOL = "mcp-memory"
_DB_NAME = "memory.db"
_CONFIG_NAME = "config.toml"
_ENV_PREFIX = "MCP_MEMORY_"
_ENV_SETTINGS = frozenset({"db_path", "port", "url", "backup_enabled", "workspace_markers"})
_DEFAULT_PORT = "8000"
_DEFAULT_DREAM_MODEL = "claude-sonnet-5-5"
_DEFAULT_DREAM_HEAVY_MODEL = "claude-opus-5-5"
_DREAM_AGENT_NAME = "dream-agent"
DREAM_SESSION_ENV = "MCP_MEMORY_DREAM_SESSION"
LOG_NAME = "mcp-memory.log"


class StateFile(StrEnum):
    """Every state file the modules write."""

    ACTIVITY = "last-activity.json"
    DREAM_STATUS = "dream-status.json"
    RECALL_PATCH_IDS = "recall-patch-ids.json"
    RECALL_TRIGGERS = "recall-triggers.json"
    HEAVY_DREAM = "heavy-dream-state.json"
    TRACKER = "memory-tracker-state.json"
    TRACKER_CONTEXT = "memory-tracker-context.json"
    NUDGES = "memory-nudges.json"
    EVAL_TELEMETRY = "eval-telemetry.json"


OLD_HEAVY_DREAM_STATE = "memory-review-state.json"


def get_config_path() -> Path:
    """Return the mcp-memory config file."""
    return tool_dir(_TOOL, "config") / _CONFIG_NAME


class _KeptEnvSource(EnvSettingsSource):
    """Read from the environment only the settings that scripts and the installed service set."""

    def get_field_value(self, field: FieldInfo, field_name: str) -> tuple[Any, str, bool]:
        if field_name not in _ENV_SETTINGS:
            return None, field_name, False
        return super().get_field_value(field, field_name)

    def __call__(self) -> dict[str, Any]:
        values = super().__call__()
        for name in _ENV_SETTINGS & FLAT_KEYS.keys():
            if (raw := self.env_vars.get(f"{_ENV_PREFIX}{name}".lower())) is not None:
                table, key = FLAT_KEYS[name]
                values.setdefault(table, {})[key] = raw
        return values


class Settings(BaseSettings):
    """The mcp-memory settings, read from the environment, then the config file, then the defaults.

    Only ``db_path``, ``port``, ``url``, ``backup.enabled`` and ``workspace_markers`` (comma-separated) are read
    from the environment, as ``MCP_MEMORY_<NAME>`` with the flat name from ``FLAT_KEYS``.
    """

    model_config = SettingsConfigDict(env_prefix=_ENV_PREFIX, extra="ignore")

    db_path: Path | None = Field(default=None, description="Database file. Unset uses the default path")
    port: int | None = Field(default=None, description="HTTP port. Unset uses the installed service's port, then 8000")
    url: str | None = Field(
        default=None,
        description="URL that dream passes, the hook plugin and the CLI use to reach the server. Overrides port",
    )
    no_service: bool = Field(
        default=False, description="Make setup-service and install leave launchd and systemd alone"
    )
    max_observation_chars: int = Field(
        default=2000,
        description="Per-entity observation character budget for reads, highest-voted first. Negative means"
        " unlimited. 0 keeps only the highest-voted observation",
    )
    dedupe_turns: int = Field(
        default=40,
        description="Tool calls for which a read shows observations it already returned as hashes. 0 disables",
    )
    strict_policy: bool = Field(
        default=False, description="Reject project-scoped user-preferences and direct task -> project relations"
    )
    surface_call_note: bool = Field(
        default=True, description="Hook plugin: add a note of matching memories to tool calls. False turns it off"
    )
    sweep_interval_seconds: float = Field(default=43200, description="How often the maintenance sweep runs")
    archive_enabled: bool = Field(
        default=True, description="Sweep: archive resolved entities left untouched for a long time"
    )
    gc_enabled: bool = Field(default=False, description="Sweep: soft-delete strongly downvoted orphan entities")
    purge: PurgeSettings = Field(default_factory=PurgeSettings, description="The sweep's purge")
    metrics: MetricsSettings = Field(default_factory=MetricsSettings, description="Usage metrics and telemetry")
    semantic_enabled: bool = Field(
        default=False,
        description="Blend dense semantic ranking into search_nodes. Needs the semantic extra and `mcp-memory embed`",
    )
    eval_cache_ttl_seconds: int = Field(default=300, description="How long a computed ranking-quality report is cached")
    backup: BackupSettings = Field(default_factory=BackupSettings, description="Database backups")
    auto_vote_window_seconds: float = Field(
        default=1800, description="How soon after a search an edit counts as an automatic +1"
    )
    auto_vote_max_per_day: int = Field(default=3, description="Per-entity daily cap on automatic votes")
    workspace_markers: Annotated[list[str], NoDecode] = Field(
        default=[],
        description="Directory names that mark a multi-package workspace root, so sibling packages share one project",
    )
    tools: ToolsSettings = Field(default_factory=ToolsSettings, description="Tools the memory-update gate counts")
    allow_subagent_writes: bool = Field(
        default=False, description="Let subagents and teammates run every memory write, not only appends"
    )
    dream: DreamSettings = Field(default_factory=DreamSettings, description="The light and heavy dream tiers")

    @model_validator(mode="before")
    @classmethod
    def _read_flat_keys(cls, data: object) -> object:
        """Move each setting's flat key into its table, unless the table sets it. Drop a table name holding a value."""
        if not isinstance(data, dict):
            return data
        values = {
            name: value
            for name, value in data.items()
            if name not in FLAT_KEYS and (name not in TABLES or isinstance(value, dict))
        }
        for name, (table, key) in FLAT_KEYS.items():
            if name in data:
                values[table] = {key: data[name], **values.get(table, {})}
        return values

    @field_validator("workspace_markers", mode="before")
    @classmethod
    def _split_comma_separated(cls, value: object) -> object:
        return [part.strip() for part in value.split(",") if part.strip()] if isinstance(value, str) else value

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,  # ruff: ignore[unused-class-method-parameter]
        dotenv_settings: PydanticBaseSettingsSource,  # ruff: ignore[unused-class-method-parameter]
        file_secret_settings: PydanticBaseSettingsSource,  # ruff: ignore[unused-class-method-parameter]
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return init_settings, _KeptEnvSource(settings_cls), TomlConfigSettingsSource(settings_cls, get_config_path())


def settings_export() -> dict[str, Any]:
    """Return the config file path, the settings JSON schema and the file's values, for ``llm-prompts settings``.

    In the values, an old flat key moves into its table unless the table already sets that key.
    ``flat_keys`` maps each old flat key in the file to its dotted setting, even one the table overrides.
    """
    path = get_config_path()
    values = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    moved = {name: target for name, target in FLAT_KEYS.items() if name in values}
    for name, (table, key) in moved.items():
        values[table] = {key: values.pop(name)} | (values[table] if isinstance(values.get(table), dict) else {})
    return {
        "config_file": str(path.absolute()),
        "schema": Settings.model_json_schema(),
        "values": values,
        "flat_keys": {name: ".".join(target) for name, target in moved.items()},
    }


def load_settings() -> Settings:
    """Return the settings as they are now, so a change to the file or the environment applies at once."""
    return Settings()


_LAUNCHD_LABEL = "com.mcp-memory"
_SYSTEMD_UNIT = Path("/etc/systemd/system/mcp-memory.service")
_PLIST_PORT_RE = re.compile(r"<key>MCP_MEMORY_PORT</key>\s*<string>(\d+)</string>")


def _launchd_plist() -> Path:
    """Return the launchd plist path under the current HOME."""
    return Path.home() / "Library" / "LaunchAgents" / f"{_LAUNCHD_LABEL}.plist"


def detect_service_port() -> str | None:
    """Return the port of an installed mcp-memory service, or None if none is installed."""
    plist = _launchd_plist()
    if plist.exists():
        match = _PLIST_PORT_RE.search(plist.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    if _SYSTEMD_UNIT.exists():
        for line in _SYSTEMD_UNIT.read_text(encoding="utf-8").splitlines():
            if line.startswith("Environment=MCP_MEMORY_PORT="):
                return line.split("=", 2)[2]
    return None


def get_default_db_path() -> Path:
    """Return the built-in default database path in the data folder, ignoring any override."""
    return tool_dir(_TOOL, "data") / _DB_NAME


def get_db_path() -> Path:
    """Return the configured database path, else the default path."""
    if explicit := load_settings().db_path:
        return explicit.expanduser()
    return get_default_db_path()


def get_data_dir() -> Path:
    """Return the directory containing the database file."""
    return get_db_path().parent


def get_state_dir() -> Path:
    """Return the folder holding the state files and the server log."""
    return tool_dir(_TOOL, "state")


def get_state_path(name: str) -> Path:
    """Return the state file ``name`` in the state folder."""
    return get_state_dir() / name


def get_dream_agent_dir() -> Path:
    """Return the persistent pi agent directory that dream spawns run in, created on demand.

    The configured directory, else ``dream-agent`` in the config folder.
    """
    if explicit := load_settings().dream.agent_dir:
        return explicit.expanduser()
    return tool_dir(_TOOL, "config") / _DREAM_AGENT_NAME


def get_workspace_markers() -> tuple[str, ...]:
    """Return the directory names that mark a multi-package workspace root.

    Empty by default so the feature stays opt-in and build-system-agnostic. When a marker
    directory is found above a package's own repository root, that outer directory is treated
    as the workspace root so sibling packages share one project scope.
    """
    return tuple(marker.strip() for marker in load_settings().workspace_markers if marker.strip())


def resolve_port() -> str:
    """Return the configured port, then the port of an installed service, then the default port."""
    port = load_settings().port
    return str(port) if port is not None else detect_service_port() or _DEFAULT_PORT


def get_memory_url() -> str:
    """Return the mcp-memory server URL that dream spawns, the hooks and the CLI connect to."""
    return load_settings().url or f"http://localhost:{resolve_port()}/mcp"


def is_server_reachable(timeout: float, url: str | None = None) -> bool:
    """Return whether a process accepts connections on the host and port of url, by default the memory URL."""
    parsed = urlparse(url or get_memory_url())
    try:
        socket.create_connection((parsed.hostname or "localhost", parsed.port or 80), timeout=timeout).close()
    except OSError:
        return False
    return True


def api_base() -> str:
    """Return the server's base URL for its HTTP API: the memory URL without its trailing ``/mcp``."""
    return get_memory_url().rstrip("/").removesuffix("/mcp")


def get_auto_vote_window_seconds() -> float:
    """Return how long after a search an edit still counts as an implicit-usefulness vote.

    The deterministic auto-vote fires only when a surfaced entity is edited within this
    window; longer windows attribute more edits to a search, shorter ones are stricter.
    """
    return load_settings().auto_vote_window_seconds


def get_auto_vote_max_per_day() -> int:
    """Return the per-entity daily cap on deterministic auto-votes, bounding score growth."""
    return load_settings().auto_vote_max_per_day


def get_dream_enabled() -> bool:
    """Return whether the autonomous dream curation pass runs (opt-in, off by default)."""
    return load_settings().dream.enabled


def get_dream_idle_seconds() -> float:
    """Return the genuine-idle window before the light dream pass fires (once per session)."""
    return load_settings().dream.idle_seconds


def get_dream_poll_seconds() -> float:
    """Return how often the idle-watcher checks whether a dream pass is due."""
    return load_settings().dream.poll_seconds


def _resolve_model(name: str) -> str:
    """Return the id this Claude Code install requests for a model name, else the name."""
    try:
        claude_models = importlib.import_module("llm_prompts.claude_models")
    except ImportError:
        return name
    return str(claude_models.resolve_model(name))


def get_dream_model() -> str:
    """Return the model id used for dream spawns."""
    return load_settings().dream.model or _resolve_model(_DEFAULT_DREAM_MODEL)


def get_dream_pi_model(*, heavy: bool) -> str | None:
    """Return the configured pi model for a dream tier, or None to fall back to the agent settings.

    A ``provider/id`` pattern pi accepts.
    """
    settings = load_settings()
    return (settings.dream.pi_model_heavy if heavy else settings.dream.pi_model_light) or None


def get_dream_pi_extensions() -> tuple[str, ...]:
    """Return the extension paths a dream pi spawn loads, e.g. the package providing the model's provider.

    Empty by default. Pi runs with extension discovery off, so a provider that comes from an
    extension must be listed here.
    """
    return tuple(str(Path(path.strip()).expanduser()) for path in load_settings().dream.pi_extensions if path.strip())


def get_pi_agent_dir() -> Path:
    """Return the user's own pi agent directory: PI_CODING_AGENT_DIR, else ``~/.pi/agent``."""
    return Path(os.environ.get("PI_CODING_AGENT_DIR") or "~/.pi/agent").expanduser()


def get_dream_timeout() -> float:
    """Return the overall timeout for a single dream spawn."""
    return load_settings().dream.timeout


def get_dream_max_votes() -> int:
    """Return the advisory cap on how many entities a single dream pass may demote."""
    return load_settings().dream.max_votes


def get_dream_heavy_enabled() -> bool:
    """Return whether the heavy structural dream tier runs (opt-in, off by default).

    Independent of the light tier - the heavy tier merges duplicates and downvotes,
    so it is enabled separately and defaults off.
    """
    return load_settings().dream.heavy_enabled


def get_dream_heavy_idle_seconds() -> float:
    """Return the genuine-idle window before the heavy dream pass fires (once per session).

    Measured from the true start of the idle session; the heavy tier fires once
    when the session's genuine idle reaches this threshold, and again each day the
    same idle session lasts.
    """
    return load_settings().dream.heavy_idle_seconds


def get_dream_heavy_poll_seconds() -> float:
    """Return how often the heavy-tier watcher checks whether a pass is due."""
    return load_settings().dream.heavy_poll_seconds


def get_dream_heavy_model() -> str:
    """Return the model id for heavy dream spawns, defaulting to Opus.

    Structural curation (merges) benefits from a stronger model than the light pass.
    """
    return load_settings().dream.heavy_model or _resolve_model(_DEFAULT_DREAM_HEAVY_MODEL)


def get_dream_heavy_timeout() -> float:
    """Return the overall timeout for a single heavy dream spawn."""
    return load_settings().dream.heavy_timeout


def get_dream_heavy_max_ops() -> int:
    """Return the advisory cap on how many entities a single heavy pass may merge or demote."""
    return load_settings().dream.heavy_max_ops


def get_purge_enabled() -> bool:
    """Return whether soft-deleted entities, observations and relations are hard-purged past the grace window.

    Off by default so a normal boot (and every test database) never silently
    hard-deletes a soft-deleted row.
    """
    return load_settings().purge.enabled


def get_purge_grace_days() -> int:
    """Return how long a soft-deleted entity is retained before it may be purged."""
    return load_settings().purge.grace_days


def get_surfaced_retention_days() -> int:
    """Return how long surfaced_entities retrieval telemetry is retained before pruning.

    Negative values mean unlimited (the default): the used_at labels are the ranking eval's
    only ground truth and cannot be regenerated once deleted.
    """
    return load_settings().metrics.surfaced_retention_days


def get_max_observation_chars() -> int:
    """Return the per-entity cumulative observation-content character budget for reads.

    Negative values mean unlimited (full detail). Zero means a literal zero-char budget
    (only the single highest-voted observation is kept). Applied best-first (highest-voted
    observations kept) so large entities stay findable without overflowing the client's context.
    """
    return load_settings().max_observation_chars


def get_dedupe_turns() -> int:
    """Return how many tool calls a sent observation stays deduplicated in a context window; 0 disables."""
    return load_settings().dedupe_turns


def get_call_metrics_enabled() -> bool:
    """Return whether per-call usage metrics (byte sizes + option usage) are recorded."""
    return load_settings().metrics.calls_enabled


def get_call_metrics_retention_days() -> int:
    """Return how long tool_calls usage telemetry is retained before pruning."""
    return load_settings().metrics.calls_retention_days


def get_sweep_interval_seconds() -> float:
    """Return how often the server's background loop runs the maintenance sweeps."""
    return load_settings().sweep_interval_seconds


def get_backup_enabled() -> bool:
    """Return whether the server backs up the database periodically and before each heavy dream pass."""
    return load_settings().backup.enabled


def get_backup_dir() -> Path:
    """Return the directory holding database backups, defaulting to ``backups`` beside the database."""
    configured = load_settings().backup.dir
    return configured.expanduser() if configured else get_data_dir() / "backups"


def get_backup_interval_seconds() -> float:
    """Return how often the server's background loop backs up the database."""
    return load_settings().backup.interval_seconds


def get_backup_keep_all_hours() -> float:
    """Return how many hours back every backup is kept before thinning to one per day."""
    return load_settings().backup.keep_all_hours


def get_backup_keep_daily() -> int:
    """Return how many days keep their newest backup once past the keep-all window."""
    return load_settings().backup.keep_daily


def get_backup_keep_weekly() -> int:
    """Return how many ISO weeks keep their newest backup."""
    return load_settings().backup.keep_weekly


def get_backup_keep_monthly() -> int:
    """Return how many months keep their newest backup."""
    return load_settings().backup.keep_monthly


def get_eval_cache_ttl_seconds() -> int:
    """Return how long a computed retrieval-quality EvalReport stays cached."""
    return load_settings().eval_cache_ttl_seconds


def get_semantic_enabled() -> bool:
    """Return whether search_nodes blends in dense semantic ranking."""
    return load_settings().semantic_enabled


def get_archive_enabled() -> bool:
    """Return whether stale resolved entities are auto-archived on startup.

    On by default, unlike the GC/purge sweeps below: leaving it off means nobody would
    ever see the feature. See the archive sweep in the storage maintenance module for the criteria.
    """
    return load_settings().archive_enabled


def get_gc_enabled() -> bool:
    """Return whether downvoted orphan entities are garbage-collected on startup.

    Off by default so a normal boot (and every test database) never reaps an
    entity. Reversible: the GC only soft-deletes, so the grace-window purge stays
    the sole path to permanent removal.
    """
    return load_settings().gc_enabled


def get_surface_call_note_enabled() -> bool:
    """Return whether the hook plugin adds the RELEVANT MEMORY note to tool calls."""
    return load_settings().surface_call_note


def get_strict_policy_enabled() -> bool:
    """Return whether stricter write-time memory policy checks are enforced.

    Off by default so existing local databases continue to work unless the user
    explicitly opts into tighter scope and relation constraints.
    """
    return load_settings().strict_policy
