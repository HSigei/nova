# Debug and Fix Package Tests

> Find and fix the root cause of failing tests within a specific Python package, ensuring all tests pass.

1. Identify failing tests in a specified package.
2. Locate the root cause of the test failures within the package's code.
3. Modify the package's code to resolve the identified issue.
4. Run tests using `python -m pytest -q` in the specified package directory to verify the fix.
5. Ensure no changes are made to the test files themselves.

<!-- written by reflection 2026-11-19 -->
