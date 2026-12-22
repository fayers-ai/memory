# Commands

`fai-memory` with no arguments runs the server in the foreground. Run `fai-memory <command> --help` for flags.

`mcp-memory` is a deprecated alias of `fai-memory` and prints a warning.

`audit`, `dev eval`, `dev metrics`, `export` and `import` call the running server at `MCP_MEMORY_URL` and fail when it is not reachable. `utils migrate-db` and `restore` work on the database file directly.

| Command | What it does |
|---|---|
| `setup-service` | Install the background service |
| `restart` | Restart the service |
| `dream` | Run a dream pass now on the running server, or a heavy dream with you on a terminal |
| `install <target>` | Register the server with an agent |
| `teardown` | Remove the service and the server from agent configs, keeping the database |
| `audit` | Hygiene report on the graph |
| `dev eval` | Search ranking quality |
| `dev metrics` | Tool usage report |
| `embed` | Embed new and changed entities for semantic search (needs the `semantic` extra) |
| `export` / `import` | Back up or merge projects |
| `restore` | Replace the database with a backup |
| `dev schema` | Print the JSON schema of the config file settings |

`--help` leaves out `utils migrate-db`, which moves the database to the default path, and `utils telemetry-flush`, which sends the running server's pending usage telemetry now.

The old names `utils audit`, `utils restore`, `utils eval`, `utils metrics`, `settings schema` and `uninstall copilot` still work until the next release. `teardown --agent copilot --keep-service` replaces `uninstall copilot` for the default Copilot config, where the `memory` entry points at a local mcp-memory URL. Use `uninstall copilot` to remove the entries from a config at another path (`--mcp-config <path>`), a `memory` entry with another URL, or the old `memory-agent` and `memory_agent` entries.

## install

`fai-memory install <target>` registers the server with an agent at the configured `url`, or `http://localhost:<port>/mcp` when no `url` is set. `fai-memory install --help` lists the targets.

## Service

`setup-service` installs a launchd job on macOS or a systemd unit on Linux (needs sudo). Re-running it without `--port` keeps the installed service's port. With `no_service` true in the config file it does nothing. On Linux, re-run it after an upgrade so the installed unit gets the latest settings.

It will not replace a `com.mcp-memory` job loaded from another plist, or on Linux an existing unit while `HOME` is not your real home.

| | macOS | Linux |
|---|---|---|
| File | `~/Library/LaunchAgents/com.mcp-memory.plist` | `/etc/systemd/system/mcp-memory.service` and `mcp-memory.socket` |
| Restart | `fai-memory restart` | `fai-memory restart` |
| Stop | `launchctl bootout "gui/$(id -u)/com.mcp-memory"` | `sudo systemctl stop mcp-memory.socket mcp-memory` |
| Uninstall | stop, then delete the plist | `sudo systemctl disable --now mcp-memory.socket mcp-memory`, delete both units, `sudo systemctl daemon-reload` |

Logs go to `mcp-memory.log` in the state folder.

## audit

```bash
fai-memory audit --project <scope>
fai-memory audit --all-projects --propose-plan
```

Read-only unless `--apply` is given. Prints a JSON report of graph hygiene problems.

`--propose-plan` prints `{"steps": [...]}` of fix-up tool calls instead. A step with `needs_review: false` is safe to apply unreviewed. Every trim is a soft delete, restorable with `restore_observations`.

`--apply` implies `--propose-plan`. It runs the `false` steps, resolves tasks that git shows done as the heavy dream does, and archives stale resolved entities, then prints `{"applied": [...], "steps": [...]}` with the steps left.

## eval

```bash
fai-memory dev eval
```

Read-only. Scores search ranking from recorded retrieval telemetry.

## metrics

```bash
fai-memory dev metrics
```

Prints JSON usage per tool: call counts, input and output bytes, and option use. Bytes stand in for tokens.

## export and import

```bash
fai-memory export <output_path>

fai-memory import <input_path>                           # list projects in the file
fai-memory import <input_path> --project a,b [--dry-run] # merge them in
```

Export writes every live project to one JSON file. Soft-deleted items and telemetry are left out.

Import only adds, so it is safe to re-run. An existing entity keeps its status, timestamps and location, gains missing observations and keeps the higher vote score. A name used by another entity type is skipped and reported. Paths are not imported. The summary prints them so you can register them with `set_metadata`.

## restore

```bash
mcp-memory restore <backup_file>
```

Replaces the database with a backup. Stop the server first. Backups are in `backup.dir` as `<db name>-<UTC timestamp>.db`. The replaced database and its WAL files are copied there first, even when damaged.

## migrate-db

```bash
mcp-memory utils migrate-db [--source <path>]
```

Moves the database to the default path and repoints the service at it, so the hook plugin and the service use the same file. The plugin does not read `MCP_MEMORY_DB_PATH`.

- It stops the service, and reads the current path from it or from `--source`.
- It refuses to overwrite a non-empty database, and stops if a server runs without a service.
- With no service and `MCP_MEMORY_DB_PATH` or `db_path` set, it leaves that database in place.
- The server and the hooks no longer fall back to the old `~/.local/share/llm-prompts/mcp-memory/data`. A database still there that no service names moves only with `--source`, before the new default database gets writes. Only the database and its sidecars move. The rest of that folder and the old dream agent folder stay put.
- `llm-prompts update` runs it after an mcp-memory update.

## Visualiser

`http://localhost:<port>/visualise` shows the memory graph and the server's status.

- Browse opens on a search box. Facets filter the results by project, type, status and, for search results, provenance. An entity's pane shows its neighbours graph to one or two hops.
- Map (`#~map`, or press `m`) shows the full graph.
- Agents (press `a`) opens a drawer with the live activity feed, call metrics, retrieval quality and the dream controls.
- `/` focuses the search box. `Escape` closes the drawer, then the entity.
