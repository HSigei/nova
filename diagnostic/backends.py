"""The online brains Nova chats with (the local Ollama brain has been removed).

Providers speak the common OpenAI-style chat protocol: OpenRouter, abliteration.ai and Pollinations.
Keys come from the .env file. If a key is rejected or out of credit the next one is tried; if a provider is
down, the next provider is tried. Keys are never logged or shown (errors are scrubbed).
"""
from __future__ import annotations

import base64
import json
import logging
import re
import time
from typing import AsyncIterator

import httpx

from brain.llm import BrainError
from core.config import env_key_entries

log = logging.getLogger("brain.backends")
CLOUD = "cloud"
SECRET = re.compile(r"(sk-or-v1-|ak_|sk-)[A-Za-z0-9_\-]{6,}")

# Only these providers can accept an image. Pollinations is text-only and returns 400 on images.
VISION_PROVIDERS = {"openrouter", "abliteration", "gemini"}

# Default vision model per provider, used only when config.json has no model and the caller
# passed none. OpenRouter IDs must be EXACT strings from https://openrouter.ai/models.
VISION_MODELS = {
    "openrouter": "qwen/qwen-2.5-vl-7b-instruct:free",
    "abliteration": "qwen/qwen2.5-vl-72b-instruct",
    "pollinations": "openai",
    "gemini": "gemini-2.5-flash",
}


def scrub(text: str) -> str:
    return SECRET.sub("[key]", str(text))


def mask(key: str | None) -> str:
    return "(no key)" if not key else f"{key[:7]}…{key[-4:]}"


class CloudError(Exception):
    def __init__(self, message: str, status: int = 0, body: str = ""):
        super().__init__(scrub(message))
        self.status = status
        self.body = scrub(body)


class KeyPool:
    def __init__(self, keys: list[str], required: bool = True, key_ids: list[str] | None = None,
                 preferred_id: str | None = None):
        self.keys = list(keys)
        self.required = required
        self._until: dict[str, float] = {}
        self._dead: set[str] = set()
        self.key_ids = {key: key_ids[i] for i, key in enumerate(self.keys) if key_ids and i < len(key_ids)}
        self.preferred_id = preferred_id
        self.last_used: str | None = None

    def candidates(self) -> list[str | None]:
        if not self.required and not self.keys:
            return [None]
        now = time.monotonic()
        keys = list(self.keys)
        preferred = next((key for key, label in self.key_ids.items() if label == self.preferred_id), None)
        if preferred in keys:
            keys.remove(preferred)
            keys.insert(0, preferred)
        return [k for k in keys if k not in self._dead and self._until.get(k, 0) <= now]

    def replace(self, keys: list[str], key_ids: list[str], preferred_id: str | None) -> None:
        retained = set(keys)
        self.keys = list(keys)
        self.key_ids = {key: key_ids[i] for i, key in enumerate(keys) if i < len(key_ids)}
        self._until = {key: until for key, until in self._until.items() if key in retained}
        self._dead.intersection_update(retained)
        self.preferred_id = preferred_id

    def cooldown(self, key: str | None, seconds: float) -> None:
        if key:
            self._until[key] = time.monotonic() + seconds

    def dead(self, key: str | None) -> None:
        if key:
            self._dead.add(key)

    def statuses(self) -> list[dict]:
        now = time.monotonic()
        return [
            {
                "id": self.key_ids.get(key, f"key-{i + 1}"),
                "masked": mask(key),
                "status": ("rejected" if key in self._dead else
                           "cooling" if self._until.get(key, 0) > now else
                           "last used" if key == self.last_used else "ready"),
                "preferred": self.key_ids.get(key) == self.preferred_id,
                "last_used": key == self.last_used,
                "cooldown_seconds": max(0, int(self._until.get(key, 0) - now)),
            }
            for i, key in enumerate(self.keys)
        ]

    @property
    def usable(self) -> bool:
        return bool(self.candidates())


def to_openai_messages(messages: list[dict]) -> list[dict]:
    out: list[dict] = []
    pending: list[str] = []
    for m in messages:
        role = m.get("role")
        if role == "assistant" and m.get("tool_calls"):
            calls, ids = [], []
            for i, c in enumerate(m["tool_calls"]):
                fn = c.get("function", c)
                args = fn.get("arguments", {})
                cid = f"call_{len(out)}_{i}"
                ids.append(cid)
                calls.append({"id": cid, "type": "function",
                              "function": {"name": fn.get("name", ""),
                                           "arguments": args if isinstance(args, str) else json.dumps(args)}})
            out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": calls})
            pending = ids
        elif role == "tool":
            out.append({"role": "tool", "tool_call_id": pending.pop(0) if pending else "call_0",
                        "content": str(m.get("content", ""))})
        else:
            out.append({"role": role, "content": str(m.get("content", ""))})
    return out


def _image_message(question: str, image_jpeg: bytes) -> dict:
    data = base64.b64encode(image_jpeg).decode("ascii")
    return {
        "role": "user",
        "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}},
        ],
    }


class OpenAICompatClient:
    def __init__(self, name: str, base_url: str, keys: list[str], models: list[str], required_key: bool = True,
                 headers: dict | None = None, timeout: float = 60.0, key_ids: list[str] | None = None,
                 preferred_id: str | None = None):
        self.name = name
        self.base = base_url.rstrip("/")
        self.pool = KeyPool(keys, required_key, key_ids, preferred_id)
        self.models = [m for m in models if m]
        self.headers = headers or {}
        self.timeout = timeout
        self._http: httpx.AsyncClient | None = None
        self.last_key: str | None = None

    @property
    def ready(self) -> bool:
        return self.pool.usable

    async def close(self) -> None:
        if self._http is not None:
            await self._http.aclose()

    async def _lines(self, method: str, url: str, headers: dict, payload: dict | None) -> AsyncIterator[str]:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=self.timeout, write=20.0, pool=5.0))
        try:
            async with self._http.stream(method, url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "replace")
                    raise CloudError(f"{self.name} answered {resp.status_code}", resp.status_code, body[:300])
                async for line in resp.aiter_lines():
                    yield line
        except CloudError:
            raise
        except httpx.TimeoutException:
            raise CloudError(f"{self.name} took too long to answer", 504) from None
        except httpx.HTTPError as exc:
            raise CloudError(f"couldn't reach {self.name} ({type(exc).__name__})", 503) from None

    async def _discover(self, key: str | None) -> list[str]:
        headers = {**self.headers, **({"Authorization": f"Bearer {key}"} if key else {})}
        text = "".join([line async for line in self._lines("GET", self.base + "/models", headers, None)])
        try:
            data = json.loads(text).get("data", [])
        except (json.JSONDecodeError, AttributeError):
            data = []
        names = [d.get("id") for d in data if isinstance(d, dict) and d.get("id")]
        if not names:
            raise CloudError(f"{self.name} didn't list any models - set one in config.json (cloud.{self.name}.models)")
        return names[:1]

    async def stream(self, messages, tools=None, options=None):
        last: CloudError | None = None
        keys = self.pool.candidates()
        if not keys:
            raise CloudError(f"no usable key for {self.name}")
        for key in keys:
            try:
                models = self.models or await self._discover(key)
            except CloudError as exc:
                last = self._note_failure(key, exc)
                continue
            bad_key = False
            for model in models:
                use_tools = tools
                for _attempt in (0, 1):
                    started = False
                    try:
                        async for ev in self._one(key, model, messages, use_tools, options or {}):
                            if key:
                                self.last_key = key
                                self.pool.last_used = key
                            started = True
                            yield ev
                        return
                    except CloudError as exc:
                        if started:
                            raise
                        last = exc
                        if use_tools and exc.status in (400, 404, 422) and "tool" in (exc.body + str(exc)).lower():
                            use_tools = None
                            continue
                        if exc.status in (401, 402, 403, 429):
                            self._note_failure(key, exc)
                            bad_key = True
                        break
                if bad_key:
                    break
        raise last or CloudError(f"{self.name} isn't available")

    def _note_failure(self, key, exc: CloudError) -> CloudError:
        if exc.status in (401, 403):
            self.pool.dead(key)
            log.warning("%s rejected key %s", self.name, mask(key))
        elif exc.status == 402:
            self.pool.cooldown(key, 3600)
            log.warning("%s key %s is out of credit", self.name, mask(key))
        elif exc.status == 429:
            self.pool.cooldown(key, 60)
        return exc

    async def _one(self, key, model, messages, tools, options) -> AsyncIterator[dict]:
        payload = {"model": model, "messages": to_openai_messages(messages), "stream": True,
                   "temperature": options.get("temperature", 0.7), "max_tokens": options.get("num_predict", 400)}
        if tools:
            payload["tools"] = tools
        headers = {"Content-Type": "application/json", **self.headers}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        import time as _time
        _t_start = _time.monotonic()
        _tools_n = len(tools) if tools else 0
        _msgs_n = len(messages) if messages else 0
        _payload_kb = len(str(payload)) // 1024
        log.info("OPENROUTER_REQUEST_START model=%s tools=%d msgs=%d payload_kb=%d", model, _tools_n, _msgs_n, _payload_kb)
        _first_byte_time = None
        t0 = time.time()
        calls: dict[int, dict] = {}
        tokens = 0
        async for line in self._lines("POST", self.base + "/chat/completions", headers, payload):
            if _first_byte_time is None:
                _first_byte_time = _time.monotonic()
                log.info("OPENROUTER_FIRST_BYTE after %.1fs", _first_byte_time - _t_start)
            line = line.strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                continue
            if "error" in data:
                err = data["error"] if isinstance(data["error"], dict) else {"message": str(data["error"])}
                raise CloudError(err.get("message", "error"),
                                 int(err.get("code") or 500) if str(err.get("code", "")).isdigit() else 500,
                                 json.dumps(err))
            if data.get("usage"):
                tokens = data["usage"].get("completion_tokens", tokens)
            choice = (data.get("choices") or [{}])[0]
            delta = choice.get("delta") or {}
            for tc in delta.get("tool_calls") or []:
                slot = calls.setdefault(tc.get("index", 0), {"name": "", "args": ""})
                fn = tc.get("function") or {}
                slot["name"] += fn.get("name") or ""
                slot["args"] += fn.get("arguments") or ""
            piece = delta.get("content") or ""
            if piece:
                tokens += 1 if not data.get("usage") else 0
                yield {"content": piece, "tool_calls": None, "stats": None}
        _total = _time.monotonic() - _t_start
        if _first_byte_time is None:
            log.info("OPENROUTER_NO_BYTES after %.1fs", _total)
        else:
            log.info("OPENROUTER_STREAM_END total=%.1fs first_byte=%.1fs", _total, _first_byte_time - _t_start)
        final = []
        for slot in calls.values():
            try:
                args = json.loads(slot["args"]) if slot["args"].strip() else {}
            except json.JSONDecodeError:
                args = {}
            if slot["name"]:
                final.append({"function": {"name": slot["name"], "arguments": args if isinstance(args, dict) else {}}})
        yield {"content": "", "tool_calls": final or None,
               "stats": {"tokens": tokens, "tok_per_s": None, "load_s": 0, "total_s": round(time.time() - t0, 1),
                         "provider": self.name}}

    async def ask_image(self, question: str, image_jpeg: bytes, model: str | None = None) -> str:
        last: CloudError | None = None
        message = _image_message(question, image_jpeg)
        keys = self.pool.candidates()
        if not keys:
            raise CloudError(f"no usable key for {self.name}")
        model_chain: list[str] = []
        if model:
            model_chain.append(model)
        for m in self.models:
            if m not in model_chain:
                model_chain.append(m)
        default = VISION_MODELS.get(self.name)
        if default and default not in model_chain:
            model_chain.append(default)
        if not model_chain:
            raise CloudError(f"{self.name} has no vision model configured")
        for key in keys:
            bad_key = False
            for candidate in model_chain:
                try:
                    return await self._one_image(key, candidate, [message])
                except CloudError as exc:
                    last = exc
                    if exc.status in (401, 402, 403, 429):
                        self._note_failure(key, exc)
                        bad_key = True
                        break
                    continue
            if bad_key:
                continue
        raise last or CloudError(f"{self.name} couldn't answer with any vision model")

    async def _one_image(self, key, model, messages) -> str:
        payload = {"model": model, "messages": messages, "max_tokens": 400, "temperature": 0.2}
        headers = {"Content-Type": "application/json", **self.headers}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        async for line in self._lines("POST", self.base + "/chat/completions", headers, payload):
            line = line.strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                continue
            if "error" in data:
                err = data["error"] if isinstance(data["error"], dict) else {"message": str(data["error"])}
                raise CloudError(err.get("message", "error"),
                                 int(err.get("code") or 500) if str(err.get("code", "")).isdigit() else 500,
                                 json.dumps(err))
            piece = ((data.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
            if piece:
                if key:
                    self.last_key = key
                    self.pool.last_used = key
                return piece
        raise CloudError(f"{self.name} returned no answer for '{model}'")


class BrainRouter:
    def __init__(self, cfg: dict):
        self.cloud_cfg = cfg["cloud"]
        self.providers: list[OpenAICompatClient] = []
        self.last_provider: str | None = None
        self._headers = {"X-Title": cfg.get("agent_name", "Companion")}
        self._timeout = float(self.cloud_cfg.get("timeout_seconds", 60))
        if not self.cloud_cfg.get("enabled", True):
            return
        for name in self.cloud_cfg.get("order", []):
            provider = self._make_provider(name, self._headers, self._timeout)
            if provider is not None:
                self.providers.append(provider)

    def _make_provider(self, name, headers, timeout):
        pc = self.cloud_cfg.get(name) or {}
        entries = env_key_entries(name.upper())
        keyless = name == "pollinations"
        if not entries and not keyless:
            return None
        preferences = self.cloud_cfg.get("key_preferences") or {}
        return OpenAICompatClient(
            name, pc.get("base_url", ""), [key for _label, key in entries],
            list(pc.get("models") or []), required_key=not keyless,
            headers=headers if name == "openrouter" else None, timeout=timeout,
            key_ids=[label for label, _key in entries], preferred_id=preferences.get(name))

    def sync_keys(self) -> None:
        if not self.cloud_cfg.get("enabled", True):
            return
        by_name = {provider.name: provider for provider in self.providers}
        refreshed = []
        for name in self.cloud_cfg.get("order", []):
            provider = by_name.get(name)
            if provider is None:
                provider = self._make_provider(name, self._headers, self._timeout)
            else:
                entries = env_key_entries(name.upper())
                preference = (self.cloud_cfg.get("key_preferences") or {}).get(name)
                provider.pool.replace([key for _label, key in entries],
                                      [label for label, _key in entries], preference)
            if provider is not None:
                refreshed.append(provider)
        self.providers = refreshed

    def key_status(self) -> list[dict]:
        statuses = []
        active = self.last_provider
        by_name = {p.name: p for p in self.providers}
        for provider in self.providers:
            statuses.append({"provider": provider.name, "active": provider.name == active,
                             "keys": provider.pool.statuses()})
        preferences = self.cloud_cfg.get("key_preferences") or {}
        for name in self.cloud_cfg.get("order", []):
            if name not in by_name:
                statuses.append({"provider": name, "active": False,
                                 "keys": [
                                     {"id": label, "masked": mask(key), "status": "ready",
                                      "preferred": label == preferences.get(name), "last_used": False,
                                      "cooldown_seconds": 0}
                                     for label, key in env_key_entries(name.upper())
                                 ]})
        from core.keypool import gemini_pool
        statuses.append({"provider": "gemini", "active": False,
                         "keys": gemini_pool().status(preferences.get("gemini"))})
        return statuses

    @property
    def provider_names(self) -> list[str]:
        return [p.name for p in self.providers]

    async def ensure(self, allow_cloud: bool = True) -> tuple[bool, str | None, str | None]:
        if not self.cloud_cfg.get("enabled", True):
            return False, None, "The online brain is switched off in config.json (cloud.enabled), and there is no local brain any more."
        if not self.providers:
            return False, None, ("No online brain is set up. Add OPENROUTER_API_KEY_1=... (or another provider key) "
                                 "to the .env file and restart me.")
        if not allow_cloud:
            return False, None, "The online brain is switched off. Right-click me and turn it back on to chat."
        if any(p.ready for p in self.providers):
            return True, CLOUD, None
        return False, None, ("None of my online brains can be used right now (keys rejected or out of credit). "
                             "Run python tools/test_brains.py to see which one needs attention.")

    async def stream_chat(self, model, messages, tools=None, options=None):
        reasons = []
        for provider in self.providers:
            if not provider.ready:
                continue
            started = False
            try:
                async for ev in provider.stream(messages, tools, options):
                    if not started:
                        self.last_provider = provider.name
                    started = True
                    yield ev
                return
            except CloudError as exc:
                if started:
                    raise BrainError(f"The online brain ({provider.name}) stopped partway: {exc}") from None
                reasons.append(f"{provider.name}: {exc}")
                log.warning("online brain %s failed: %s", provider.name, exc)
        raise BrainError("I couldn't reach an online brain (" + "; ".join(reasons or ["none set up"]) + ").")

    async def chat_once(self, model, messages, **options):
        parts = []
        async for ev in self.stream_chat(model, messages, None, options):
            parts.append(ev["content"])
        return "".join(parts)

    async def ask_image(self, question: str, image_jpeg: bytes, model: str | None = None) -> str:
        """Ask any vision-capable provider (in cloud.order) about an image.
        Skips Pollinations (text only) and tries the rest in order until one answers."""
        if not self.providers:
            raise BrainError("No online vision provider is configured. Add OPENROUTER_API_KEY to .env, "
                             "or set GEMINI_API_KEY for the built-in fallback.")
        reasons: list[str] = []
        for provider in self.providers:
            if provider.name not in VISION_PROVIDERS:
                reasons.append(f"{provider.name}: not used for images")
                continue
            if not provider.ready:
                reasons.append(f"{provider.name}: no usable key")
                continue
            try:
                answer = await provider.ask_image(question, image_jpeg, model=model)
                if answer.strip():
                    self.last_provider = provider.name
                    return answer
                reasons.append(f"{provider.name}: empty answer")
            except CloudError as exc:
                reasons.append(f"{provider.name}: {exc}")
                log.warning("vision via %s failed: %s", provider.name, exc)
        raise BrainError("I couldn't describe the picture with any online brain. (" + "; ".join(reasons) + ")")

    async def close(self) -> None:
        for p in self.providers:
            await p.close()