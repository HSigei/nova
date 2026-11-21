# Fix Calculation of Price in Shop Package

> Use this skill to correct price calculation logic in the shop package to avoid double taxation.

1. Identify the function responsible for price calculation (e.g., calc_price in pricing.py)
2. Review the function's logic against its documentation to ensure compliance
3. Remove any incorrect additions (like VAT) that contradict the function's intended behavior
4. Run tests to verify that the changes do not break existing functionality (e.g., python -m pytest -q in the relevant directory)

<!-- written by reflection 2026-11-19 -->
