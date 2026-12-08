"""Routes for dream passes that a client runs against this server."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.requests import Request
from starlette.responses import JSONResponse

from mcp_memory.curation import dream_client

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer


def not_json(request: Request) -> JSONResponse | None:
    """Return a 415 response when the request body is not declared as JSON."""
    if request.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json":
        return None
    return JSONResponse({"started": False, "reason": "Content-Type must be application/json"}, status_code=415)


async def body_field(request: Request, key: str) -> object:
    """Return field ``key`` of a JSON object body, or None when it is missing or the body is invalid."""
    try:
        body = await request.json()
    except (ValueError, TypeError):
        return None
    return body.get(key) if isinstance(body, dict) else None


async def json_token(request: Request) -> str | JSONResponse:
    """Return the ``token`` field of a JSON body, else a 415 or 400 response."""
    if (refused := not_json(request)) is not None:
        return refused
    token = await body_field(request, "token")
    if not isinstance(token, str):
        return JSONResponse({"reason": "token is required"}, status_code=400)
    return token


def register_client_pass_routes(mcp: MCPServer) -> None:
    """Register the routes that claim, renew and report a client-run dream pass."""

    @mcp.custom_route("/api/dream/pass", methods=["POST"], include_in_schema=False)  # type: ignore[untyped-decorator]
    async def api_dream_pass(request: Request) -> JSONResponse:
        """Claim a dream pass that the caller runs. Body: ``{"tier": "light"|"heavy"|"due"}``.

        Returns a ``token`` to renew and report with, the lease in seconds and the pass ``spec`` to run.
        """
        if (refused := not_json(request)) is not None:
            return refused
        tier = await body_field(request, "tier")
        if not isinstance(tier, str):
            return JSONResponse({"started": False, "reason": "tier is required"}, status_code=400)
        result = await dream_client.claim_client_pass(tier)
        return JSONResponse(
            result, status_code=200 if result["started"] or result["reason"] == dream_client.NOTHING_DUE else 409
        )

    @mcp.custom_route("/api/dream/renew", methods=["POST"], include_in_schema=False)  # type: ignore[untyped-decorator]
    async def api_dream_renew(request: Request) -> JSONResponse:
        """Renew the lease of a client-run pass. Body: ``{"token": str}`` from the claim."""
        token = await json_token(request)
        if isinstance(token, JSONResponse):
            return token
        if not dream_client.renew_client_pass(token):
            return JSONResponse({"reason": "the pass no longer holds the dream slot"}, status_code=409)
        return JSONResponse({})

    @mcp.custom_route("/api/dream/report", methods=["POST"], include_in_schema=False)  # type: ignore[untyped-decorator]
    async def api_dream_report(request: Request) -> JSONResponse:
        """Record a client-run pass's result and free the slot. Body: ``{"token": str, "result": {...}}``."""
        if (refused := not_json(request)) is not None:
            return refused
        token = await body_field(request, "token")
        result = dream_client.parse_spawn_result(await body_field(request, "result"))
        if not isinstance(token, str) or result is None:
            return JSONResponse({"reason": "token and a valid result are required"}, status_code=400)
        if not await dream_client.report_client_pass(token, result):
            return JSONResponse({"reason": "the pass no longer holds the dream slot"}, status_code=409)
        return JSONResponse({})
