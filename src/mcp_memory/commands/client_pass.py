"""Run a dream pass's agent on this machine against the server at ``url``."""

from __future__ import annotations

import contextlib
import sys
import threading
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from collections.abc import Callable

# A claim waits for the server's own part of the pass, such as its backup before a heavy pass.
_CLAIM_TIMEOUT_SECONDS = 600
# Lease renewals per lease period, so a slow renewal still lands in time.
_LEASE_RENEWALS = 4


def run_client_pass(
    tier: str,
    dream_api: Callable[..., dict[str, object]],
    run: Callable[[dict[str, Any]], dict[str, object]] | None = None,
) -> dict[str, object]:
    """Claim a pass of ``tier``, run it here while renewing the lease, report it and return the dream state.

    ``run`` takes the claimed pass spec and returns the result to report. It defaults to running the spec's agent.
    Exits when no pass is due.
    """
    from mcp_memory.curation.dream_client import run_client_spec

    claim = dream_api("dream/pass", {"tier": tier}, timeout=_CLAIM_TIMEOUT_SECONDS)
    if not claim["started"]:
        print("No dream pass is due.")
        sys.exit(0)
    token = claim["token"]
    print(f"Started {tier} dream pass on this machine.")
    done = threading.Event()

    def renew() -> None:
        with contextlib.suppress(SystemExit):
            while not done.wait(cast("float", claim["lease_seconds"]) / _LEASE_RENEWALS):
                dream_api("dream/renew", {"token": token}, refused="dream lease not renewed")

    threading.Thread(target=renew, daemon=True).start()
    try:
        result = (run or run_client_spec)(cast("dict[str, Any]", claim["spec"]))
    finally:
        done.set()
    dream_api("dream/report", {"token": token, "result": result}, refused="dream result not recorded")
    return dream_api("dream")
