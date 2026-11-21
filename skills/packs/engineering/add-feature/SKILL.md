---
name: add-feature
description: Add a feature to an existing codebase so it fits the project's structure and is covered by tests. Use for "add", "implement", "support X", "make it do Y" in a project that already exists.
roles: [researcher, builder, critic]
checks:
  - The feature works when run the way a user would use it (command, page or API call), and the proof is reported.
  - New tests cover the feature, and the full test suite passes.
  - The change follows the project's existing patterns (folder layout, naming, libraries) and adds no unrequested dependencies.
---

# Add a feature

1. **Map the project** (or use the saved project map): stack, entry points, where similar features live, how tests run. Run the tests once before changing anything so you know the starting state.
2. **Find the nearest existing example** of something similar and copy its pattern: same layers, same naming, same error handling.
3. **Plan the smallest complete version**: files to touch, data changes (migrations), UI or API surface, tests. For a big feature, split it and hand pieces to builders one at a time.
4. **Write the test first when you can**, then the code. Keep functions small; don't refactor unrelated code in the same change.
5. **Run it for real**: the tests, plus one real use (run the command, open the page with check_page, call the endpoint).
6. **Report** what changed (files), how to use it, and the proof.

> **Real projects:** if `mcp__serena__*` tools exist, activate the project, use `get_symbols_overview`/`find_symbol` instead of reading whole files, run `find_referencing_symbols` before changing anything other code calls, and use `replace_symbol_body` for whole-function rewrites.
