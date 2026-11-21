---
name: refactor-safely
description: Restructure, clean up, rename or split code without changing what it does. Use for "refactor", "clean up", "simplify", "split this file", "rename", "remove duplication".
roles: [builder, critic]
checks:
  - The test suite passed before the change and passes after it, with the same number of tests or more.
  - Public behaviour (outputs, APIs, CLI flags, file formats) is unchanged unless the user asked otherwise.
  - No leftover references to old names (searched with a whole-project search).
---

# Refactor safely

1. **Pin current behaviour.** Run the tests and record the count. If coverage of the code you'll touch is thin, add characterization tests first (call it, record the current output, assert on it).
2. **Small steps.** One kind of change at a time (rename, then move, then extract). Run the tests after each step.
3. **Renames:** if the Serena code tools are listed, use mcp__serena__rename_symbol (one call renames the definition and every use), then search the whole project for the old name in strings, templates, configs and docs. Without Serena, search for the old name before and after.
4. **Don't mix in fixes.** If you find a bug, note it and report it; fix it separately only if asked.
5. **Report** what moved where, the before/after test counts, and anything you noticed but didn't change.

> **Real projects:** if `mcp__serena__*` tools exist, activate the project, use `get_symbols_overview`/`find_symbol` instead of reading whole files, run `find_referencing_symbols` before changing anything other code calls, and use `replace_symbol_body` for whole-function rewrites.
