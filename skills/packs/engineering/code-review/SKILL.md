---
name: code-review
description: Review code or a change (a diff, a file, a pull request, a folder) for real bugs, security holes and risky design, with evidence. Use for "review", "check my code", "is this right", "audit".
roles: [researcher, critic]
checks:
  - Every finding names a file and line, a concrete input or situation that triggers it, and the consequence.
  - Findings are ordered most severe first; style nits are left out unless asked for.
  - Suspected bugs were confirmed by running code or a test where that was possible.
---

# Review code

1. **Understand intent.** Read the change and what it's for (commit message, README, user's words). Review against what it's meant to do.
2. **Read whole files** that the change touches, plus callers of changed functions (with Serena, find_referencing_symbols lists every caller). A diff alone hides context.
3. **Hunt by category**, in this order:
   - Correctness: wrong conditions, off-by-one, null/empty inputs, error paths, concurrency, resource leaks, time and timezone, money as floats.
   - Security: injection (SQL, shell, HTML), path traversal, secrets in code, missing auth checks, unsafe deserialization, SSRF.
   - Data loss: overwrites without backup, migrations that drop data, deletes without confirmation.
   - Performance only where it clearly matters (N+1 queries, loops over network calls).
4. **Prove it.** For each suspected bug, write the input that breaks it. Run it when you can (a quick test or `python -c`). Drop findings you can't make concrete.
5. **Report**: severity (critical/high/medium/low), `file:line`, what breaks and when, a suggested fix. Say plainly if you found nothing serious.

> **Real projects:** if `mcp__serena__*` tools exist, activate the project, use `get_symbols_overview`/`find_symbol` instead of reading whole files, run `find_referencing_symbols` before changing anything other code calls, and use `replace_symbol_body` for whole-function rewrites.
