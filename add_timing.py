import re
from pathlib import Path

ROOT = Path(r"C:\Users\Harry\Downloads\nova2")

# ─── Patch backends.py ─────────────────────────────────────────────
backends_path = ROOT / "brain" / "backends.py"
backends = backends_path.read_text(encoding="utf-8")

if "OPENROUTER_REQUEST_START" not in backends:
    if "import time as _time" not in backends:
        backends = "import time as _time\n" + backends

    # Inject timing at the start of _one's payload-building section
    pattern = r'(async def _one\(self[^)]+\)[^:]*:\s*\n)(\s+)(payload = .*?)(\n\s+async for line in self\._lines)'
    def inject(m):
        indent = m.group(2)
        return (m.group(1) + m.group(2) + m.group(3) +
                f'\n{indent}_t_start = _time.monotonic()' +
                f'\n{indent}_first_byte_time = None' +
                f'\n{indent}log.info("OPENROUTER_REQUEST_START model=%s tools=%d msgs=%d payload_kb=%d", model, len(tools or []), len(messages), len(str(payload)) // 1024)' +
                f'\n{indent}async for line in self._lines')
    new_backends = re.sub(pattern, inject, backends, count=1, flags=re.DOTALL)

    if new_backends != backends:
        backends = new_backends
        backends = backends.replace(
            'async for line in self._lines("POST", self.base + "/chat/completions", headers, payload):\n',
            'async for line in self._lines("POST", self.base + "/chat/completions", headers, payload):\n' +
            '            if _first_byte_time is None:\n' +
            '                _first_byte_time = _time.monotonic()\n' +
            '                log.info("OPENROUTER_FIRST_BYTE after %.1fs", _first_byte_time - _t_start)\n'
        )
        backends_path.write_text(backends, encoding="utf-8")
        print("OK: backends.py patched")
    else:
        print("FAIL: backends.py pattern not matched — need manual edit")
else:
    print("OK: backends.py already has timing logs")

# ─── Patch server.py ───────────────────────────────────────────────
server_path = ROOT / "brain" / "server.py"
server = server_path.read_text(encoding="utf-8")

if "GEN_START text=" not in server:
    if "import time as _time" not in server:
        server = "import time as _time\n" + server

    pattern = r'(async def run_generation\([^)]*\) -> None:\s*\n)'
    server = re.sub(pattern, r'\1    import time as _time\n    _t_start = _time.monotonic()\n    log.info("GEN_START text=%r", (text or "")[:50])\n', server, count=1)

    server = server.replace(
        'async with state.gen_lock:',
        'log.info("GEN_LOCK_WAIT after %.2fs", _time.monotonic() - _t_start)\n    async with state.gen_lock:\n        log.info("GEN_LOCK_ACQUIRED after %.2fs", _time.monotonic() - _t_start)',
        1
    )
    server_path.write_text(server, encoding="utf-8")
    print("OK: server.py patched (basic)")
else:
    print("OK: server.py already has GEN_START")