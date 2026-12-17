"""The version entries of the tracked tools and overlays, resolved once per process."""

from __future__ import annotations

import json
from types import ModuleType
from typing import Any

_cache: dict[int, dict[str, Any]] = {}


def resolved_versions(core: ModuleType) -> dict[str, Any]:
    """Return the ``versions`` and ``overlays`` entries the core resolves, cached per core module."""
    key = id(core)
    if key not in _cache:
        config = core.read_config()
        body = json.dumps({"versions": core.versions(config), "overlays": core.overlay_versions(config)})
        _cache[key] = json.loads(core.resolve_versions(body))
    return _cache[key]


def clear_versions() -> None:
    """Forget the resolved entries."""
    _cache.clear()
