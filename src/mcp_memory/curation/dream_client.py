"""Dream passes that a client runs against this server: the server claims the slot and prepares the pass, the
client runs its agent and reports the result."""

from __future__ import annotations

import asyncio
import contextlib
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
import secrets
import time
from typing import Any, cast

from mcp_memory.web import activity

from . import dream, dream_status

# How long a client-run pass holds the dream slot without a renewal.
CLIENT_LEASE_SECONDS = 120.0
NOTHING_DUE = "nothing due"


@dataclass
class _ClientPass:
    """A pass that a client runs: the server prepares its ``PassSpec``, the client runs it and reports the result."""

    token: str = field(default_factory=lambda: secrets.token_hex(16))
    expires: float = 0.0
    spec: asyncio.Future[dream.PassSpec] = field(default_factory=lambda: asyncio.get_running_loop().create_future())
    result: asyncio.Future[dream.SpawnResult] = field(
        default_factory=lambda: asyncio.get_running_loop().create_future()
    )
    task: asyncio.Task[None] | None = None

    def renew(self) -> None:
        """Hold the slot for another lease."""
        self.expires = time.monotonic() + CLIENT_LEASE_SECONDS

    async def run(self, spec: dream.PassSpec) -> dream.SpawnResult:
        """Hand ``spec`` to the client and wait for its result, failing once the client stops renewing."""
        self.renew()
        self.spec.set_result(spec)
        while (remaining := self.expires - time.monotonic()) > 0:
            with contextlib.suppress(TimeoutError):
                return await asyncio.wait_for(asyncio.shield(self.result), remaining)
        return dream._failed_spawn("dream lease expired: the client stopped renewing it", "lease_expired")


# The backend that runs the current task's pass on the client that claimed it, if any.
client_backend: ContextVar[dream.DreamBackend | None] = ContextVar("client_backend", default=None)
# The client-run pass holding the slot, if any.
_client_holder: _ClientPass | None = None


async def _run_client_claimed(client: _ClientPass, spec: dream.TierSpec) -> None:
    global _client_holder  # ruff: ignore[global-statement]
    client_backend.set(dream.DreamBackend("client", lambda _binary, pass_spec: client.run(pass_spec)))
    try:
        await dream._run_claimed(spec)
    finally:
        _client_holder = None


async def claim_client_pass(tier: str) -> dict[str, object]:
    """Claim the dream slot for a pass of ``tier`` that the caller runs, or of the tier due when ``tier`` is "due".

    Returns the release ``token`` and the prepared pass ``spec``, once the server has done its own part, such as
    the backup before a heavy pass.
    """
    global _client_holder  # ruff: ignore[global-statement]
    now = time.monotonic()
    if tier == "due":
        due = dream._due_tiers(dream._session, now, activity.idle_seconds(), dream._enabled_tiers())
        spec = due[0] if due else None
        if spec is None:
            return {"started": False, "reason": NOTHING_DUE}
    elif (spec := dream._TIERS_BY_NAME.get(tier)) is None:
        return {"started": False, "reason": "unknown tier"}
    if not dream._claim_dream():
        return {"started": False, "reason": "already running"}
    if tier == "due":
        dream._session.fired[spec.name] = now
    client = _client_holder = _ClientPass()
    client.task = asyncio.create_task(_run_client_claimed(client, spec))
    waiters: list[asyncio.Future[Any]] = [client.spec, client.task]
    await asyncio.wait(waiters, return_when=asyncio.FIRST_COMPLETED)
    if not client.spec.done():
        status = dream_status.read_status()
        last_pass = status["last_pass"] if status else None
        return {"started": False, "reason": last_pass["audit_text"] if last_pass else "pass failed"}
    return {
        "started": True,
        "token": client.token,
        "lease_seconds": CLIENT_LEASE_SECONDS,
        "spec": asdict(client.spec.result()),
    }


def _held_by(token: str) -> _ClientPass | None:
    client = _client_holder
    if client is None or not token.isascii() or not secrets.compare_digest(client.token, token):
        return None
    return client


def renew_client_pass(token: str) -> bool:
    """Renew the lease of the client-run pass claimed with ``token``, returning False if it no longer holds the slot."""
    if (client := _held_by(token)) is None:
        return False
    client.renew()
    return True


async def report_client_pass(token: str, result: dream.SpawnResult) -> bool:
    """Record the result of the client-run pass claimed with ``token`` and free the slot.

    Returns False if the pass no longer holds the slot.
    """
    if (client := _held_by(token)) is None or client.result.done():
        return False
    client.result.set_result(result)
    if client.task is not None:
        await client.task
    return True


def run_client_spec(fields: dict[str, Any]) -> dream.SpawnResult:
    """Run the pass a server prepared, as ``asdict`` of its ``PassSpec``, on this machine."""
    return asyncio.run(dream._run_pass(dream.PassSpec(**fields)))


def parse_spawn_result(value: object) -> dream.SpawnResult | None:
    """Return a client's reported pass result as a ``SpawnResult``, or None when it is malformed."""
    if not isinstance(value, dict) or not isinstance(value.get("ok"), bool) or not isinstance(value.get("text"), str):
        return None
    error_type = value.get("error_type")
    metrics = {key: value.get(key) for key in dream_status.RunMetrics.__required_keys__}
    if (error_type is not None and not isinstance(error_type, str)) or any(
        metric is not None and (isinstance(metric, bool) or not isinstance(metric, int | float))
        for metric in metrics.values()
    ):
        return None
    return cast("dream.SpawnResult", {**metrics, "text": value["text"], "ok": value["ok"], "error_type": error_type})
