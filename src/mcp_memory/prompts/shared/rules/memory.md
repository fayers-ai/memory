---
description: Guide the agent on using mcp-memory for persistent memory.
---

# mcp-memory

- `global`: preferences, patterns, cross-project knowledge - never project summaries, repos, paths, configs. `<repo-name>`: the rest. MUST match an entity's scope to its subject before appending.
- Locating a repo or file: MUST check `list_metadata(kind="paths")` and memory before `find`/`grep`/`ls`. MUST register an unmapped repo or worktree with `set_metadata(kind="paths", add=[...])`.
- Server down: MUST run `fai-memory restart`, then call the memory tool again. If that fails, ask the user to reload MCP.

## Start

Unless a `Startup block: recent memory` is present, `read_graph`. Then `search_nodes` on `global` and `<repo-name>` (keywords, `user-preferences`, `pattern/`s, ticket IDs, `status="in-progress"`); `get_entity_with_relations` on hits and `project/<repo-name>` (`entityType="task"`); summarize decisions, constraints and pitfalls before planning.

## Working

- MUST pass `get_entity_with_relations`, `add_observations` or `set_entity_status` only an entity name, and `create_entities` only a relation target, from a search hit, a tool result, or a name these rules give. MUST NOT build one from a work key, branch or PR title.
- MUST pass the project of the entity's source (spawn prompt, search hit or tool result), never the cwd note's project. MUST run `search_all_projects` before calling an entity missing.
- MUST write silently as you go, never batched: discoveries, decisions, feedback, facts. Failures and insights go to `global`.
- MUST record only what code and git can't show: a decision and why, a gotcha, a preference, where something lives, an external outcome (merge, deploy, close). MUST NOT narrate steps.
- Each piece of work and user follow-up MUST be its own related `task/` entity, created before code.
  Its first observation MUST state the user's goal (and the why, where given) in short own words, with provenance `user`. MUST NOT quote the user's messages verbatim.
  MUST record an option the user accepts, or a follow-up, in own words as the task's goal, provenance `user`. This is no approval to act.
- A `task/` MUST link to the `feature/` it changes with `implements`. A `feature/` MUST link to its `project/` with `part-of`. MUST `search_nodes` for the `feature/` first. Link a hit, else create it in the same `create_entities` call with relations inline.
- E.g. `create_entities {"project":"<project>","entities":[{"name":"task/<TICKET-ID>-<slug>","observations":["<goal>"],"provenance":"user","relations":[{"target":"feature/<project>/<capability>","type":"implements"}]}]}`.
- E.g. `add_observations {"project":"<project>","provenance":"observed","observations":[{"entityName":"task/<TICKET-ID>-<slug>","contents":["<fact>"]}]}`.
- A plan of ordered steps MUST be one `task/` per step, each linking to the step it waits on with `depends-on` and to its `feature/` with `implements`.
- New information that replaces or contradicts an observation: MUST `search_nodes` for it first, then `edit_observation` it in place, or delete it, in the same step.
- MUST record a confirmed external change (merge, deploy, close) in the same response. Plans MUST include memory updates.
- A subagent MAY append (`add_observations` without `triggers`, `vote`) after a `search_nodes` for duplicates. Its `add_observations` MUST pass provenance `observed` or `inferred`. Its reply MUST name what it wrote. Every other write is main's, after a fresh read, unless `allow_subagent_writes` is set.
- A memory hook block MUST get a real memory write on the NEXT tool call, never a placeholder shell command.
- Every observation write MUST pass `provenance`: `user` for what the user said, asked, decided or corrected, `observed` for what you read or ran, `inferred` for your own unchecked conclusion.
  It is one field per `create_entities` entity or `add_observations` call.
- MUST put facts of different provenance in separate calls. A delegate's claim keeps its observed or inferred tag, and an untagged one is `inferred`.
- `edit_observation` MUST pass `provenance` when the edit changes the claim's origin.
- Observation text MUST NOT contain a date, a time, or a `User`/`Observed`/`Inferred` prefix. The `provenance` field and server timestamp carry them.
- Recording a do-not-run gotcha (a command that must not run, or only under a condition): MUST pass `triggers: [{kind: "pattern", value: "<regex over the call input>"}]` so the hook blocks the first matching call.
- MUST render a presented `vote_score` as stars (e.g. ★3). MUST vote +3/-3 on a memory the user directly instructed, +1/-1 otherwise.
- Before you mark the task as complete: MUST record lasting facts only. MUST record reusable lessons in `global`. MUST set the task `resolved`.

## Recommending

Memory is a snapshot: except `user-preferences`, MUST re-check lists, measurements and source-pointing facts live before quoting, on pushback, or before costly action. Surface conflicts to the user, never pick a side. MUST verify an `inferred` observation before quoting it.
