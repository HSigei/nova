---
name: fix-bug
description: Find and fix a bug in existing code (failing tests, a crash, wrong output, an error message) by reproducing it, finding the root cause, fixing it and proving the fix. Use for "fix", "it's broken", "tests fail", "error when...", tracebacks.
roles: [researcher, builder, critic]
checks:
  - The original failure was reproduced before any change, and the command used is reported.
  - The failing tests or reproduction now pass, and the full test suite still passes.
  - Test files were not weakened or edited to make them pass (unless the user asked for it).
  - The report names each root cause and the line that fixed it.
---

# Fix a bug

> **Real projects:** if `mcp__serena__*` tools exist, activate the project, use `get_symbols_overview`/`find_symbol` instead of reading whole files, run `find_referencing_symbols` before changing anything other code calls, and use `replace_symbol_body` for whole-function rewrites.

## 1. Reproduce first
- Find how the project runs its tests (project map, README, pytest.ini, package.json scripts). Run the failing test or command and save the exact error.
- No reproduction, no fix. If you can't reproduce, say what you ran and what you saw, then ask.

## 2. Find the root cause
- Read the whole function around the traceback line, and its callers. Read each file whole in one call. If the Serena code tools are listed, use find_symbol (include_body) and find_referencing_symbols to read a function and all its callers directly.
- Write one line per suspected cause: "X happens because Y". There are often several bugs; read every failing test's message, not just the first.
- Common causes: off-by-one in slices or ranges (`[1:]`), percent vs fraction (`/100`), float money math (`int(x*100)` → use `round` or Decimal), mutable default arguments, wrong comparison (`is` vs `==`), missing await, wrong path base, encoding, timezone-naive dates.

## 3. Fix the cause, not the symptom
- The smallest change that fixes the cause. Don't catch-and-ignore exceptions, don't special-case the test's input, never edit the tests to pass.
- Keep the code style of the file.

## 4. Prove it
- Re-run the failing tests, then the whole suite. Paste the final summary line (e.g. `5 passed`).
- If there was no test for the bug, add a small one when the project has a test suite.

## 5. Report
- Each root cause in one sentence, the fix, and the test output. No claims you didn't verify.
