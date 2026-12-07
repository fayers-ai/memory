low := `command -v nice > /dev/null && echo "nice -n 10"`
sibling_llm_prompts := `d="$(dirname "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)")")/llm-prompts"; [ -d "$d" ] && printf %s "$d"; true`
uv_run := low + " " + if sibling_llm_prompts == "" { "uv run" } else { "uv run --with-editable " + quote(sibling_llm_prompts) }

# Half the cores this process may use, at least 4 where it may use that many.
test_cores := `python3 -c 'import os; n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(); print(max(n // 2, min(n, 4)))'`

@_default: lint _local

[parallel]
ci: lint-check _checks (test "-vv" "--cov=.")

[parallel]
_local: _checks test

[parallel]
_checks: dead-code-check duplicate-check naming-check type-check js-test js-check js-lint ascii-code file-length

lint:
    {{uv_run}} ruff check --fix src/ tests/ scripts/
    {{uv_run}} ruff format src/ tests/ scripts/

lint-check:
    {{uv_run}} ruff check src/ tests/ scripts/

# Skips the built bundle, which vendors d3.
ascii-code:
    git grep -nP '[^\x00-\x7f]' -- '*.py' '*.ts' '*.js' '*.mjs' ':!src/mcp_memory/static'; test $? -eq 1

# Fails a new file over max lines, or an existing file over max plus 10% that grew (ignoring import and blank lines) since the merge-base with main (or FILE_LENGTH_BASE). Skips test files.
file-length max="400":
    #!/usr/bin/env bash
    base="${FILE_LENGTH_BASE:-}"
    if [ -z "$base" ]; then
        git fetch -q origin +refs/heads/main:refs/remotes/origin/main || { echo "file-length: cannot fetch origin main" >&2; exit 1; }
        if ! base="$(git merge-base origin/main HEAD 2> /dev/null)"; then
            mapfile -t parents < <(git cat-file -p HEAD | sed -n 's/^parent //p')
            if [ "${#parents[@]}" -eq 2 ]; then
                base="${parents[0]}"
                git fetch -q --depth 1 origin "$base" || { echo "file-length: cannot fetch the merge commit's base $base" >&2; exit 1; }
            else
                git fetch -q --unshallow origin 2> /dev/null
                base="$(git merge-base origin/main HEAD)" || { echo "file-length: no merge-base with origin/main" >&2; exit 1; }
            fi
        fi
    fi
    paths=('*.py' '*.ts' '*.mjs' ':(exclude,glob)**/tests/**' ':(exclude,glob)**/*.test.ts' ':(exclude,glob)**/test_*.py')
    status=0
    non_import_lines() {
        awk '/^[ \t]*(import|from)[ \t]/ { in_import = ($0 ~ /\([^)]*$/); next } in_import { if ($0 ~ /\)/) in_import = 0; next } /^[ \t]*$/ { next } { n++ } END { print n + 0 }'
    }
    allowance=$(( {{max}} + {{max}} / 10 ))
    check() {
        local lines before after
        lines="$(wc -l < "$1")"
        [ "$lines" -gt {{max}} ] || return 0
        git check-attr linguist-generated -- "$1" | grep -qE ': (set|true)$' && return 0
        if ! git cat-file -e "$base:$2" 2> /dev/null; then
            echo "file-length: $1 is a new file with $lines lines, over {{max}}" >&2
            status=1
            return
        fi
        [ "$lines" -gt "$allowance" ] || return 0
        before="$(git show "$base:$2" 2> /dev/null | non_import_lines)"
        after="$(non_import_lines < "$1")"
        if [ "$after" -gt "$before" ]; then
            echo "file-length: $1 has $lines lines, over $allowance, and $after non-import lines, up from $before at the base" >&2
            status=1
        fi
    }
    while IFS= read -r -d '' kind && IFS= read -r -d '' path; do
        old="$path"
        if [[ $kind == R* ]]; then IFS= read -r -d '' path; fi
        check "$path" "$old"
    done < <(git diff -z -M --name-status --diff-filter=d "$base" -- "${paths[@]}")
    while IFS= read -r -d '' path; do check "$path" "$path"; done < <(git ls-files -z --others --exclude-standard -- "${paths[@]}")
    exit "$status"

dead-code-check:
    {{uv_run}} vulture

# schema.py is frozen migration history that repeats the models on purpose.
duplicate-check:
    {{uv_run}} pylint --persistent=n --disable=all --enable=duplicate-code --ignore=schema.py src/

type-check:
    {{uv_run}} mypy src/

naming-check:
    {{uv_run}} python tests/naming_check.py src/mcp_memory/storage

naming-check-final:
    {{uv_run}} python tests/naming_check.py src/mcp_memory/storage --final

test *args:
    {{uv_run}} pytest {{ if args =~ '--pdb' { "-p no:xdist" } else { "-n " + test_cores + " --dist worksteal" } }} {{args}}

playwright-install:
    {{uv_run}} playwright install chromium

js-test:
    {{low}} node --test tests/js/*.test.mjs

@_pnpm:
    pnpm install --frozen-lockfile

# Rebuild the committed visualiser bundle from frontend/src.
js-build: _pnpm
    {{low}} pnpm build

js-lint: _pnpm
    {{low}} pnpm exec biome lint --error-on-warnings

js-check: _pnpm
    {{low}} pnpm type-check
    {{low}} pnpm --silent bundle | cmp -s - src/mcp_memory/static/visualise.js || { echo "js-check: src/mcp_memory/static/visualise.js is stale, run just js-build" >&2; exit 1; }
    {{low}} pnpm --silent bundle-worker | cmp -s - src/mcp_memory/static/visualise-worker.js || { echo "js-check: src/mcp_memory/static/visualise-worker.js is stale, run just js-build" >&2; exit 1; }
    {{low}} pnpm --silent bundle-css | cmp -s - src/mcp_memory/static/visualise.css || { echo "js-check: src/mcp_memory/static/visualise.css is stale, run just js-build" >&2; exit 1; }

measure-visualise *args:
    uv run scripts/measure_visualise.py {{args}}

baseline:
    {{uv_run}} python -m tests.eval.regen_baseline

# Compare bm25 column weights on public BEIR datasets (downloads them once).
bench-beir *args:
    {{uv_run}} python -m tests.eval.beir_bench {{args}}

beir_diff_datasets := "scifact nfcorpus"

ranking_paths := "src/mcp_memory/storage src/mcp_memory/migrations src/mcp_memory/usage/eval.py tests/eval/beir_bench.py"

# Set to --dense (just beir_dense=--dense bench-beir-diff) to also score the fused bm25+embedding ranker.
beir_dense := ""
beir_embed_cache := env("HOME") / ".cache/mcp-memory-beir-embed/vectors.db"
beir_embed_flag := if beir_dense == "" { "" } else { "--embed-cache " + quote(beir_embed_cache) }
beir_uv_extra := if beir_dense == "" { "" } else { "--extra semantic" }

# Embed the BEIR diff datasets into the embedding cache, so bench-beir-diff --dense skips the model.
bench-beir-warm:
    {{uv_run}} --extra semantic python -m tests.eval.beir_bench --dump "$(mktemp)" --dense --embed-cache {{quote(beir_embed_cache)}} {{beir_diff_datasets}}

# Compare BEIR ranking per query with ref's when ranking code changed. Fails on a pooled nDCG@10 drop.
bench-beir-diff ref="origin/main" *args:
    #!/usr/bin/env bash
    if git diff --quiet {{ref}} -- {{ranking_paths}}; then
        echo "No ranking code changed since {{ref}}."
        exit 0
    fi
    base_dir="../$(basename "$PWD")-beir-base"
    dumps="$(mktemp -d)"
    git worktree add --detach "$base_dir" {{ref}} >&2 || exit 1
    trap 'git worktree remove --force "$base_dir"; rm -r "$dumps"' EXIT
    cp tests/eval/beir_bench.py "$base_dir/tests/eval/beir_bench.py"
    (cd "$base_dir" && uv sync --locked {{beir_uv_extra}} >&2) || exit 1
    if ! incompatible=$(cd "$base_dir" && uv run python -c 'from tests.eval.beir_bench import INCOMPATIBLE_EXIT; print(INCOMPATIBLE_EXIT)'); then
        echo "No base measurement: {{ref}} lacks code the harness imports."
        exit 0
    fi
    (cd "$base_dir" && {{low}} uv run {{beir_uv_extra}} python -m tests.eval.beir_bench --dump "$dumps/base.json" {{beir_dense}} {{beir_embed_flag}} {{beir_diff_datasets}} >&2) &
    base_pid=$!
    head_status=0
    {{uv_run}} {{beir_uv_extra}} python -m tests.eval.beir_bench --dump "$dumps/head.json" {{beir_dense}} {{beir_embed_flag}} {{beir_diff_datasets}} >&2 || head_status=$?
    base_status=0
    wait "$base_pid" || base_status=$?
    if [ "$head_status" -ne 0 ]; then exit 2; fi
    if [ "$base_status" -eq "$incompatible" ]; then
        echo "No base measurement: {{ref}} lacks code the harness calls."
        exit 0
    fi
    if [ "$base_status" -ne 0 ]; then exit 1; fi
    {{uv_run}} python -m tests.eval.beir_bench --compare "$dumps/base.json" "$dumps/head.json" {{args}}

baseline-compare base head *args:
    {{uv_run}} python -m tests.eval.compare_baseline --base {{base}} --head {{head}} {{args}}

upgrade_fixture := "tests/fixtures/upgrade-seed.json"
upgrade_project := "upgrade-smoke"

upgrade-seed:
    #!/usr/bin/env bash
    command -v mcp-memory > /dev/null || { echo "upgrade-seed: no mcp-memory on PATH" >&2; exit 1; }
    mcp-memory import {{upgrade_fixture}} --project {{upgrade_project}} || { echo "upgrade-seed: import into the server on port ${MCP_MEMORY_PORT:-default} failed" >&2; exit 1; }

upgrade-smoke:
    #!/usr/bin/env bash
    command -v mcp-memory > /dev/null || { echo "upgrade-smoke: no mcp-memory on PATH" >&2; exit 1; }
    export_file="$(mktemp)"
    trap 'rm "$export_file"' EXIT
    mcp-memory export "$export_file" > /dev/null || { echo "upgrade-smoke: mcp-memory export failed" >&2; exit 1; }
    facts='.projects["{{upgrade_project}}"] | [(.entities[]? | "entity \(.name) (\(.entity_type))", (.name as $name | .observations[] | "observation on \($name): \(.content)")), (.relations[]? | "relation \(.source) -\(.relation_type)-> \(.target)")]'
    missing="$(jq -nr --slurpfile seed {{upgrade_fixture}} --slurpfile export "$export_file" "(\$seed[0] | $facts) - (\$export[0] | $facts) | .[]")" || { echo "upgrade-smoke: could not read the export" >&2; exit 1; }
    if [ -n "$missing" ]; then
        printf 'upgrade-smoke: the export lost seeded data:\n%s\n' "$missing" >&2
        exit 1
    fi
    expected="$({{uv_run}} python -c 'from mcp_memory.migrations.schema import MIGRATIONS; print(max(m.version for m in MIGRATIONS))')" || { echo "upgrade-smoke: could not read the highest migration from the checkout" >&2; exit 1; }
    actual="$(jq -r .schema_version "$export_file")"
    if [ "$actual" != "$expected" ]; then
        echo "upgrade-smoke: schema_version is $actual, expected the highest migration $expected" >&2
        exit 1
    fi
    audit="$(mcp-memory audit --project {{upgrade_project}})" || { echo "upgrade-smoke: mcp-memory audit failed" >&2; exit 1; }
    findings="$(jq -r 'to_entries[] | select(.value | type == "array" and length > 0) | "\(.key): \(.value | tojson)"' <<< "$audit")" || { echo "upgrade-smoke: could not read the audit report" >&2; exit 1; }
    if [ -n "$findings" ]; then
        printf 'upgrade-smoke: the audit found issues in the seeded data:\n%s\n' "$findings" >&2
        exit 1
    fi
    echo "upgrade-smoke: seeded data, schema_version $actual and audit all pass"

bench-diff ref="origin/main" *args:
    #!/usr/bin/env bash
    base_dir="../$(basename "$PWD")-bench-base"
    remove_artefacts() {
        for artefact in .bench-*.json; do
            if [ -e "$artefact" ]; then rm "$artefact"; fi
        done
    }
    remove_artefacts
    git worktree add --detach "$base_dir" {{ref}} >&2 || exit 1
    cleanup() {
        git worktree remove --force "$base_dir"
        remove_artefacts
    }
    trap cleanup EXIT
    if ! (cd "$base_dir" && uv sync --locked >&2 && just baseline >&2 && cp tests/eval/baseline.json "$OLDPWD/.bench-base.json"); then
        echo "No base measurement: {{ref}} could not be measured with its own code."
        exit 0
    fi
    cross_args=()
    if ! git diff --quiet {{ref}} -- tests/eval ':!tests/eval/test_*' ':!tests/eval/compare_baseline.py' ':!tests/eval/badge_endpoints.py'; then
        (cd "$base_dir" && uv run --project "$OLDPWD" python -m tests.eval.regen_baseline >&2 && cp tests/eval/baseline.json "$OLDPWD/.bench-head-on-base-data.json")
        cross_args=(--head-on-base-data .bench-head-on-base-data.json)
    fi
    just baseline >&2 || exit 2
    just baseline-compare .bench-base.json tests/eval/baseline.json "${cross_args[@]}" {{args}}
