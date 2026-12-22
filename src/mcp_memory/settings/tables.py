"""The config file's tables of settings, and the flat key each setting had before it moved into its table."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class BackupSettings(BaseModel):
    """Database backups."""

    enabled: bool = Field(
        default=True, description="Back up the database on start, every interval and before each heavy dream pass"
    )
    dir: Path | None = Field(
        default=None, description="Directory holding database backups. Unset uses backups beside the database"
    )
    interval_seconds: float = Field(default=21600, description="How often the server backs up the database")
    keep_all_hours: float = Field(default=6, description="Hours back that keep every backup")
    keep_daily: int = Field(default=7, description="Days that keep their newest backup")
    keep_weekly: int = Field(default=4, description="ISO weeks that keep their newest backup")
    keep_monthly: int = Field(default=6, description="Months that keep their newest backup")


class PurgeSettings(BaseModel):
    """The sweep's permanent delete of soft-deleted items."""

    enabled: bool = Field(
        default=False, description="Sweep: permanently delete items soft-deleted before the grace window"
    )
    grace_days: int = Field(default=30, description="Grace window for the purge")


class MetricsSettings(BaseModel):
    """Usage metrics and retrieval telemetry."""

    calls_enabled: bool = Field(default=True, description="Record per-call usage metrics")
    calls_retention_days: int = Field(default=90, description="Days to keep call metrics")
    surfaced_retention_days: int = Field(
        default=-1, description="Days to keep retrieval telemetry. Negative means forever. The ranking eval needs it"
    )


class ToolsSettings(BaseModel):
    """The tools and agents the hook plugin's memory-update gate treats specially."""

    readonly_agents: list[str] = Field(default=[], description="Extra agent types exempt from the memory-update gate")
    edit: list[str] = Field(
        default=[], description="Extra file-edit tool names, counted at reduced weight toward the gate"
    )
    wrapper: list[str] = Field(default=[], description="Extra tools that run other tool calls, counted as one call")
    uncounted: list[str] = Field(default=[], description="Extra bookkeeping tools not counted toward the gate")


class DreamSettings(BaseModel):
    """The light and heavy dream tiers."""

    enabled: bool = Field(default=False, description="Enable the light dream tier")
    idle_seconds: float = Field(default=1800, description="Idle time before the light pass fires")
    poll_seconds: float = Field(default=300, description="How often to check whether the light pass is due")
    model: str | None = Field(default=None, description="Claude model id for the light tier. Applies to claude -p only")
    timeout: float = Field(default=300, description="Timeout per light pass, seconds")
    max_votes: int = Field(default=15, description="Advisory cap on entities and observations demoted per light pass")
    heavy_enabled: bool = Field(
        default=False, description="Enable the heavy dream tier and turn off the heavy-dream nudge"
    )
    heavy_idle_seconds: float = Field(default=1800, description="Idle time before the heavy pass fires")
    heavy_poll_seconds: float = Field(default=900, description="How often to check whether the heavy pass is due")
    heavy_model: str | None = Field(
        default=None, description="Claude model id for the heavy tier. Applies to claude -p only"
    )
    heavy_timeout: float = Field(default=1800, description="Timeout per heavy pass, seconds")
    heavy_max_ops: int = Field(default=75, description="Advisory cap on structural changes per heavy pass")
    pi_model_light: str | None = Field(default=None, description="Pi model for the light tier, as provider/id")
    pi_model_heavy: str | None = Field(default=None, description="Pi model for the heavy tier, as provider/id")
    pi_extensions: list[str] = Field(
        default=[], description="Pi extension paths to load, for a model provider that an extension supplies"
    )
    agent_dir: Path | None = Field(
        default=None, description="The pi dream agent directory. Unset uses the default path"
    )


TABLES: dict[str, type[BaseModel]] = {
    "backup": BackupSettings,
    "dream": DreamSettings,
    "purge": PurgeSettings,
    "metrics": MetricsSettings,
    "tools": ToolsSettings,
}
_FLAT_NAMES = {
    ("metrics", "calls_enabled"): "call_metrics_enabled",
    ("metrics", "calls_retention_days"): "call_metrics_retention_days",
    ("metrics", "surfaced_retention_days"): "surfaced_retention_days",
    ("tools", "readonly_agents"): "readonly_agents",
    ("tools", "edit"): "edit_tools",
    ("tools", "wrapper"): "wrapper_tools",
    ("tools", "uncounted"): "uncounted_tools",
}
FLAT_KEYS: dict[str, tuple[str, str]] = {
    _FLAT_NAMES.get((table, key), f"{table}_{key}"): (table, key)
    for table, model in TABLES.items()
    for key in model.model_fields
}
"""Each setting's flat top-level key from before the tables, mapped to its table and its key in that table."""
