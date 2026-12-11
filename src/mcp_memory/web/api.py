"""The server's generic /api/call route, which lets the hooks and CLI use the database through the server."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import hashlib
import inspect
import json
from pathlib import Path
import textwrap
from typing import TYPE_CHECKING, Any

from starlette.responses import JSONResponse

from mcp_memory.curation.audit import audit_graph, propose_plan
from mcp_memory.curation.dream import heavy_dreaming_runnable
from mcp_memory.curation.github_issues import IssueStates
from mcp_memory.curation.plan_apply import apply_safe_steps, archive_stale, resolve_done_tasks
from mcp_memory.db.export_import import export_database, import_projects, validate_export
from mcp_memory.search.embedder import enabled_embedder
from mcp_memory.storage.pure.ranking import surface_terms
from mcp_memory.storage.services.ids import missing_entity_message
from mcp_memory.usage.eval import evaluate_cached_async
from mcp_memory.usage.metrics import usage_report
from mcp_memory.util.path_resolver import normalize_path

from .visualise import get_project_paths

if TYPE_CHECKING:
    from collections.abc import Callable

    from mcp.server.mcpserver import MCPServer
    from starlette.requests import Request

    from mcp_memory.models import Entity
    from mcp_memory.storage import Storage

_START_OBSERVATION_CHARS = 80
_SURFACE_OBSERVATION_CHARS = 200
_SURFACE_MAX_OBSERVATIONS = 3
_START_PROJECT_RELATIONS = 15


def _safe_project(anchor: Path, basename: str, db: Storage) -> str | None:
    """Return the project an anchor may be safely registered to, or None.

    Only identifies a project that already exists, never invents one:
    - if the anchor (or an ancestor) is already registered, reuse that project - this
      also means an existing mapping is never overwritten;
    - else if a sibling package under the anchor is already mapped to a single project,
      reuse it so the whole workspace collapses to that scope;
    - else if a project scope already exists whose name matches the repository-root
      folder name (case-insensitively), pin to that project;
    - otherwise return None so the caller prompts for deliberate registration.
    """
    existing = db.projects.get_project_for_path(str(anchor))
    if existing:
        return existing
    anchor_norm = Path(normalize_path(str(anchor)))
    below = {project for project, registered in db.projects.paths() if Path(registered).is_relative_to(anchor_norm)}
    if len(below) == 1:
        return next(iter(below))
    for project in db.projects.names():
        if project.casefold() == basename.casefold():
            return project
    return None


def _entity_lines(entity: Entity) -> tuple[str, str]:
    """Return an entity's line without and with its first observation."""
    details = [entity.entity_type]
    if entity.status:
        details.append(entity.status)
    brief = f"- {entity.name} ({', '.join(details)})"
    observation = _first_observation(entity)
    return brief, f"{brief}: {observation}" if observation else brief


def _first_observation(entity: Entity) -> str:
    """Return an entity's first observation, shortened, or an empty string when it has none."""
    if not entity.observations:
        return ""
    return textwrap.shorten(entity.observations[0].content, _START_OBSERVATION_CHARS, placeholder="...")


def _recent_memory(db: Storage, repo: str, left: int | None) -> str:
    """Return the recent memory of `global` and the repo project, fitted to the characters left.

    Every entity name is included. First observations, then the repo project entity's relations,
    are added in order while they fit.

    Args:
        db: The database to read.
        repo: The workspace's memory project.
        left: The characters available, or None for no limit.

    Returns:
        The rendered memory.
    """
    project_entity = f"project/{repo}"
    global_entities = db.reads.recent("global", max_observation_chars=0)["entities"]
    repo_entities = db.reads.recent(repo, max_observation_chars=0)["entities"]
    try:
        graph = db.reads.get_entity_with_relations(repo, project_entity, max_observation_chars=0)
    except ValueError:
        graph = None
    relations: list[str] = []
    if graph is not None:
        repo_entities = [graph["entity"], *(entity for entity in repo_entities if entity.name != project_entity)]
        relations = [
            f"{source} -{relation.relation_type}-> {target}"
            for relation in graph["relations"][:_START_PROJECT_RELATIONS]
            for source, target in [relation.labels()]
        ]
    next_links = [db.reads.get_entity(repo, name, max_observation_chars=0) for name in db.maintenance.next_links(repo)]
    lines: list[tuple[str, str]] = []
    for heading, entities, extra in (
        ("## global", global_entities, []),
        (f"\n## {repo}", repo_entities, relations),
        ("\n## next", next_links, []),
    ):
        if entities:
            lines.append((heading, heading))
            lines.extend(_entity_lines(entity) for entity in entities)
            lines.extend(("", relation) for relation in extra)
    shown = [brief for brief, _ in lines]
    for index, (_, full) in enumerate(lines):
        fuller = [*shown[:index], full, *shown[index + 1 :]]
        if left is not None and len("\n".join(line for line in fuller if line)) > left:
            break
        shown = fuller
    return "\n".join(line for line in shown if line).strip("\n")


def _register_workspace(db: Storage, args: dict[str, Any]) -> str | None:
    project = _safe_project(Path(args["anchor"]), args["basename"], db)
    if project is not None:
        db.projects.add_path(project, args["anchor"])
    return project


def _audit(db: Storage, args: dict[str, Any]) -> object:
    project = args["project"]
    applied: list[str] | None = None
    issues = IssueStates()
    if args.get("apply"):
        applied = [
            *apply_safe_steps(db, propose_plan(db, audit_graph(db, project), issues)),
            *resolve_done_tasks(db, project, issues),
            *archive_stale(db, project),
        ]
    report = audit_graph(db, project)
    if applied is not None:
        return {"applied": applied, "steps": propose_plan(db, report, issues)}
    return {"steps": propose_plan(db, report, issues)} if args["plan"] else report


def _import(db: Storage, args: dict[str, Any]) -> dict[str, Any]:
    summary = import_projects(db, validate_export(args["data"]), args["projects"], dry_run=args["dry_run"])
    return asdict(summary)


def _recall_triggers(db: Storage, args: dict[str, Any]) -> dict[str, Any]:
    """Return the trigger rows and their etag, or only the etag when it matches the caller's."""
    rows = db.observations.trigger_rows()
    etag = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    return {"etag": etag} if args["etag"] == etag else {"etag": etag, "rows": rows}


def _surface_relevant(db: Storage, args: dict[str, Any]) -> list[dict[str, Any]]:
    """Return each strong match with its status and its best-voted observations, trimmed to a fixed budget.

    `content` also gives the shortened first observation.
    """
    entities = db.reads.surface_relevant(args["projects"], args["message"], limit=args["limit"])
    found = [(entity.project_name or "", entity) for entity in entities]
    seen = {(project, entity.name) for project, entity in found}
    for project, name in _dense_surface(db, args):
        if (project, name) not in seen and len(found) < args["limit"]:
            found.append((project, db.reads.get_entity(project, name, max_observation_chars=0)))
    terms = surface_terms(args["message"])
    return [_surfaced(db, project, entity, terms) for project, entity in found]


def _dense_surface(db: Storage, args: dict[str, Any]) -> list[tuple[str, str]]:
    """Return the close dense matches of the message when semantic search is on and installed, else nothing."""
    embedder = enabled_embedder()
    if embedder is None:
        return []
    from mcp_memory.search import semantic  # ruff: ignore[import-outside-top-level] - optional extra

    projects, message, limit = args["projects"], args["message"], args["limit"]
    return semantic.surface_names(db, embedder, semantic.DEFAULT_MODEL, projects, message, limit=limit)


def _surfaced(db: Storage, project: str, entity: Entity, terms: set[str]) -> dict[str, Any]:
    """Return an entity's surface payload, its observations sharing the most message terms first, then best-voted."""
    full = db.reads.get_entity(project, entity.name, max_observation_chars=-1)
    ranked = sorted(full.observations, key=lambda observation: -len(terms & surface_terms(observation.content)))
    kept = ranked[:_SURFACE_MAX_OBSERVATIONS]
    return {
        "project": project,
        "entity": entity.name,
        "content": _first_observation(entity),
        "status": full.status or "",
        "observations": [
            textwrap.shorten(observation.content, _SURFACE_OBSERVATION_CHARS, placeholder="...") for observation in kept
        ],
        "hashes": [observation.content_hash for observation in kept],
        "omitted": len(full.observations) - len(kept),
    }


async def _eval(db: Storage, args: dict[str, Any]) -> dict[str, Any]:
    return asdict(await evaluate_cached_async(db, args["k"], args["since"], args["min_content_tokens"]))


_OPERATIONS: dict[str, Callable[[Storage, dict[str, Any]], Any]] = {
    "project-paths": lambda db, _args: get_project_paths(db),
    "group-members": lambda db, args: db.projects.group_members(args["project"]),
    "entity-exists": lambda db, args: db.entities.exists_in(args["name"], args["project"]),
    "entity-missing": lambda db, args: missing_entity_message(db.connection, args["name"], args["project"]),
    "projects-linked": lambda db, args: db.entities.projects_linked(args["first"], args["second"]),
    "recent-memory": lambda db, args: _recent_memory(db, args["project"], args["left"]),
    "register-workspace": _register_workspace,
    "audit": _audit,
    "eval": _eval,
    "metrics": lambda db, args: asdict(usage_report(db, args["since"])),
    "export": lambda db, _args: export_database(db),
    "import": _import,
    "dream-heavy": lambda _db, _args: heavy_dreaming_runnable(),
    "recall-triggers": _recall_triggers,
    "surface-relevant": _surface_relevant,
}


def register_api_routes(mcp: MCPServer, get_db: Callable[[], Storage]) -> None:
    """Register ``POST /api/call/<operation>``, which runs a named operation on the database."""

    @mcp.custom_route("/api/call/{operation}", methods=["POST"], include_in_schema=False)  # type: ignore[untyped-decorator]
    async def api_call(request: Request) -> JSONResponse:
        operation = _OPERATIONS.get(request.path_params["operation"])
        if operation is None:
            return JSONResponse({"error": "unknown operation"}, status_code=404)
        try:
            args = await request.json()
            if inspect.iscoroutinefunction(operation):
                return JSONResponse(await operation(get_db(), args))
            return JSONResponse(await asyncio.to_thread(operation, get_db(), args))
        except KeyError as exc:
            return JSONResponse({"error": f"missing argument: {exc.args[0]}"}, status_code=400)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
