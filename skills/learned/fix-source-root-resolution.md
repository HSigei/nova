# Fix Source-Root Resolution

> When source mappers produce partial maps because relative paths resolve against workspace instead of project root, implement a single root resolver and thread absolute paths through all mapper entry points.

1. Record baseline: current CWD and source-map builder output (file count, node count).
2. Create core/paths.py with nova_root() function: (a) If NOVA2_ROOT env var set, validate it's a directory or raise clear error. (b) Else walk up from __file__ until finding a directory containing pyproject.toml, setup.py, .git, or run.py. (c) Else fall back to Path.cwd().resolve() with warnings.warn so fallback is never silent. Return absolute Path.
3. Find every function that builds a source or symbol map. Change each entry point to accept root: Path | None = None and start with root = root or nova_root().
4. Pass root (absolute Path) to all tool calls (tools.read_file, tools.glob, tools.grep, tools.list_dir, tools.find) instead of relative paths.
5. Verify fix: re-run source-map builder and confirm file count and node count match expected project scope.

<!-- written by reflection 2026-11-21 -->
