"""The online brains Nova chats with, and the failover that keeps a turn alive when one of them breaks.

Every provider speaks the OpenAI chat protocol. Keys come from the .env file (PROVIDER_API_KEY,
PROVIDER_API_KEY_2, PROVIDER_API_KEYS=a,b). Providers listed in config.json cloud.order are tried in that
order; a provider only needs its key in .env - base URL and models have built-in defaults (see DEFAULTS).

Failover, from small to large:
  * key      - 401/403 retire the key, 402 rests it an hour, 429 rests it for Retry-After (or 60s).
  * model    - unknown model / bad request / context too long moves to the provider's next model.
  * provider - timeouts, 5xx, dropped connections and empty answers move to the next provider, and trip a
               circuit breaker so the next turns skip it (10s, 20s, 40s ... up to 5 min) until it recovers.
  * deadline - no first token within cloud.first_token_seconds, or silence for cloud.stall_seconds
               mid-answer, counts as a failure instead of hanging for a minute.
  * hedge    - if the provider is slow to start (cloud.hedge_seconds), the next one is asked in parallel and
               whichever answers first wins; the loser is cancelled.
  * resume   - if a provider dies partway through an answer, the next one is asked to carry on from the
               exact point it stopped, and any overlap it repeats is trimmed, so the user sees one answer.
Keys are never logged or shown (errors are scrubbed).
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import random
import re
import time
from typing import AsyncIterator

import httpx

from brain.routing import tier_of

from brain.llm import BrainError
from brain.repair import parse_args
from core.config import env_key_entries

log = logging.getLogger("brain.backends")

# Recent key / failover events for the "API key log" in settings (never holds key values).
import collections as _collections
import time as _time_mod
KEYLOG: _collections.deque = _collections.deque(maxlen=200)
_KEYLOG_WORDS = ("key", "credit", "rate limit", "failover", "failed", "hedg", "rejected", "quota")


class _KeyLogHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            text = record.getMessage()
        except Exception:
            return
        if text.startswith(("LLM_REQUEST", "LLM_DONE")) or not any(w in text.lower() for w in _KEYLOG_WORDS):
            return
        KEYLOG.append({"t": _time_mod.time(), "level": record.levelname.lower(), "text": text[:300]})


log.addHandler(_KeyLogHandler())
CLOUD = "cloud"
SECRET = re.compile(r"(sk-or-v1-|sk-ant-|ak_|sk-|gsk_|csk-|nvapi-|AIza|ghp_|github_pat_)[A-Za-z0-9_\-]{6,}")

# Built-in endpoints, so cloud.order + a key in .env is all a provider needs. config.json overrides these.
DEFAULTS: dict[str, dict] = {
    "deepseek":     {"base_url": "https://api.deepseek.com/v1", "models": ["deepseek-chat"]},
    "openrouter":   {"base_url": "https://openrouter.ai/api/v1", "models": ["deepseek/deepseek-chat-v3.1", "google/gemini-2.5-flash"]},
    "abliteration": {"base_url": "https://api.abliteration.ai/v1", "models": ["abliterated-model-large-v2"]},
    "groq":         {"base_url": "https://api.groq.com/openai/v1", "models": ["llama-3.3-70b-versatile"]},
    "cerebras":     {"base_url": "https://api.cerebras.ai/v1", "models": ["gpt-oss-120b"]},
    "nvidia":       {"base_url": "https://integrate.api.nvidia.com/v1", "models": ["meta/llama-3.3-70b-instruct"]},
    "mistral":      {"base_url": "https://api.mistral.ai/v1", "models": ["mistral-small-latest"]},
    "github":       {"base_url": "https://models.github.ai/inference", "models": ["openai/gpt-4.1-mini"]},
    "gemini":       {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "models": ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]},
    "openai":       {"base_url": "https://api.openai.com/v1", "models": ["gpt-4.1-mini"]},
    "pollinations": {"base_url": "https://text.pollinations.ai/openai", "models": ["openai"], "keyless": True},
    # Keyless free providers (catalog from github.com/0xzr/freellmpool; every model here passed a two-step
    # tool-calling test on 2026-11-19). No key, no sign-up: they must be called WITHOUT an Authorization header.
    "ovh":          {"base_url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1", "keyless": True,
                     "models": ["gpt-oss-120b", "Qwen3.5-397B-A17B", "Meta-Llama-3_3-70B-Instruct",
                                "Mistral-Small-3.2-24B-Instruct-2506"]},
    "kilo":         {"base_url": "https://api.kilo.ai/api/gateway", "keyless": True,
                     "models": ["kilo-auto/free", "nvidia/nemotron-3-ultra-550b-a55b:free", "openrouter/free",
                                "nvidia/nemotron-3.5-lightning:free", "cohere/north-mini-code:free"]},
    "llm7":         {"base_url": "https://api.llm7.io/v1", "keyless": True, "models": ["default", "fast"]},
}

# Where to get a key for each built-in provider (shown as a link in Settings).
PROVIDER_INFO: dict[str, dict] = {
    "deepseek":     {"label": "DeepSeek", "key_url": "https://platform.deepseek.com/api_keys"},
    "openrouter":   {"label": "OpenRouter", "key_url": "https://openrouter.ai/settings/keys"},
    "abliteration": {"label": "Abliteration", "key_url": "https://abliteration.ai"},
    "groq":         {"label": "Groq", "key_url": "https://console.groq.com/keys"},
    "cerebras":     {"label": "Cerebras", "key_url": "https://cloud.cerebras.ai/platform"},
    "nvidia":       {"label": "NVIDIA NIM", "key_url": "https://build.nvidia.com/settings/api-keys"},
    "mistral":      {"label": "Mistral", "key_url": "https://console.mistral.ai/api-keys"},
    "github":       {"label": "GitHub Models", "key_url": "https://github.com/settings/personal-access-tokens"},
    "gemini":       {"label": "Google Gemini", "key_url": "https://aistudio.google.com/apikey"},
    "openai":       {"label": "OpenAI", "key_url": "https://platform.openai.com/api-keys"},
    "pollinations": {"label": "Pollinations (no key)", "key_url": "https://pollinations.ai"},
    "ovh":          {"label": "OVHcloud AI Endpoints (no key)", "key_url": "https://endpoints.ai.cloud.ovh.net"},
    "kilo":         {"label": "Kilo Gateway (no key)", "key_url": "https://kilo.ai"},
    "llm7":         {"label": "LLM7 (no key needed)", "key_url": "https://token.llm7.io"},
}

# Ready-made OpenAI-compatible providers people commonly add (base_url + a default model + key page).
PROVIDER_PRESETS: dict[str, dict] = {
    "anthropic":  {"label": "Anthropic", "base_url": "https://api.anthropic.com/v1", "model": "claude-sonnet-5-5", "key_url": "https://console.anthropic.com/settings/keys"},
    "together":   {"label": "Together AI", "base_url": "https://api.together.xyz/v1", "model": "meta-llama/Llama-3.3-70B-Instruct-Turbo", "key_url": "https://api.together.ai/settings/api-keys"},
    "fireworks":  {"label": "Fireworks", "base_url": "https://api.fireworks.ai/inference/v1", "model": "accounts/fireworks/models/llama-v3p3-70b-instruct", "key_url": "https://fireworks.ai/account/api-keys"},
    "xai":        {"label": "xAI (Grok)", "base_url": "https://api.x.ai/v1", "model": "grok-3-mini", "key_url": "https://console.x.ai"},
    "perplexity": {"label": "Perplexity", "base_url": "https://api.perplexity.ai", "model": "sonar", "key_url": "https://www.perplexity.ai/settings/api"},
    "moonshot":   {"label": "Moonshot (Kimi)", "base_url": "https://api.moonshot.ai/v1", "model": "kimi-k2-0711-preview", "key_url": "https://platform.moonshot.ai/console/api-keys"},
    "qwen":       {"label": "Alibaba Qwen", "base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "model": "qwen-plus", "key_url": "https://modelstudio.console.alibabacloud.com/?tab=playground#/api-key"},
    "sambanova":  {"label": "SambaNova", "base_url": "https://api.sambanova.ai/v1", "model": "Meta-Llama-3.3-70B-Instruct", "key_url": "https://cloud.sambanova.ai/apis"},
    "hyperbolic": {"label": "Hyperbolic", "base_url": "https://api.hyperbolic.xyz/v1", "model": "meta-llama/Llama-3.3-70B-Instruct", "key_url": "https://app.hyperbolic.xyz/settings"},
    "requesty":   {"label": "Requesty (free tier)", "base_url": "https://router.requesty.ai/v1", "model": "google/gemma-4-31b-it", "key_url": "https://app.requesty.ai/api-keys"},
    "modelscope": {"label": "ModelScope (2,000 free calls/day)", "base_url": "https://api-inference.modelscope.cn/v1", "model": "Qwen/Qwen3.5-27B", "key_url": "https://modelscope.cn/my/myaccesstoken"},
    "huggingface": {"label": "Hugging Face", "base_url": "https://router.huggingface.co/v1", "model": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "key_url": "https://huggingface.co/settings/tokens"},
    "aion":       {"label": "Aion Labs", "base_url": "https://api.aionlabs.ai/v1", "model": "aion-labs/aion-3.0-mini", "key_url": "https://www.aionlabs.ai"},
    "siliconflow": {"label": "SiliconFlow", "base_url": "https://api.siliconflow.cn/v1", "model": "Qwen/Qwen3-8B", "key_url": "https://cloud.siliconflow.cn/account/ak"},
    "vercel":     {"label": "Vercel AI Gateway", "base_url": "https://ai-gateway.vercel.sh/v1", "model": "nvidia/nemotron-3.5-lightning", "key_url": "https://vercel.com/dashboard/ai-gateway"},
    "cohere":     {"label": "Cohere", "base_url": "https://api.cohere.ai/compatibility/v1", "model": "command-r-plus-08-2024", "key_url": "https://dashboard.cohere.com/api-keys"},
    "ollama":     {"label": "Ollama Cloud", "base_url": "https://ollama.com/v1", "model": "gpt-oss:120b", "key_url": "https://ollama.com/settings/keys"},
    "zai":        {"label": "Z.ai (GLM)", "base_url": "https://api.z.ai/api/paas/v4", "model": "glm-4.6", "key_url": "https://z.ai/manage-apikey/apikey-list"},
}


def provider_catalog(cloud_cfg: dict) -> list[dict]:
    """Every provider the Settings screen can show: built-ins, presets and custom ones in config.json."""
    order = list(cloud_cfg.get("order") or [])
    names = list(dict.fromkeys(order + list(DEFAULTS) + list(PROVIDER_PRESETS)
                               + [k for k, v in cloud_cfg.items() if isinstance(v, dict) and v.get("base_url")]))
    out = []
    for name in names:
        user = cloud_cfg.get(name) if isinstance(cloud_cfg.get(name), dict) else {}
        info = {**PROVIDER_PRESETS.get(name, {}), **PROVIDER_INFO.get(name, {})}
        base = (user or {}).get("base_url") or DEFAULTS.get(name, {}).get("base_url") or info.get("base_url", "")
        models = (user or {}).get("models") or DEFAULTS.get(name, {}).get("models") or ([info["model"]] if info.get("model") else [])
        out.append({"name": name, "label": (user or {}).get("label") or info.get("label") or name,
                    "key_url": (user or {}).get("key_url") or info.get("key_url", ""), "base_url": base,
                    "models": list(models), "enabled": name in order,
                    "builtin": name in DEFAULTS, "preset": name in PROVIDER_PRESETS,
                    "custom": name not in DEFAULTS and name not in PROVIDER_PRESETS,
                    "keyless": bool((user or {}).get("keyless") or DEFAULTS.get(name, {}).get("keyless"))})
    return out


# Only these providers can accept an image. Pollinations is text-only and returns 400 on images.
VISION_PROVIDERS = {"openrouter", "abliteration", "gemini", "openai", "github"}

# Default vision model per provider, used only when config.json has no model and the caller
# passed none. OpenRouter IDs must be EXACT strings from https://openrouter.ai/models.
VISION_MODELS = {
    "openrouter": "qwen/qwen-2.5-vl-7b-instruct:free",
    "abliteration": "qwen/qwen2.5-vl-72b-instruct",
    "pollinations": "openai",
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-4.1-mini",
    "github": "openai/gpt-4.1-mini",
}

TRANSIENT = {0, 408, 409, 425, 500, 502, 503, 504, 520, 522, 524, 529}
_CONTEXT = re.compile(r"context|too long|too many tokens|maximum.{0,20}length|reduce the length", re.I)
_MODEL = re.compile(r"model.{0,40}(not found|does not exist|unavailable|not supported|invalid)|no endpoints|unknown model", re.I)


def scrub(text: str) -> str:
    return SECRET.sub("[key]", str(text))


def mask(key: str | None) -> str:
    return "(no key)" if not key else f"{key[:7]}…{key[-4:]}"


class CloudError(Exception):
    def __init__(self, message: str, status: int = 0, body: str = "", retry_after: float | None = None):
        super().__init__(scrub(message))
        self.status = status
        self.body = scrub(body)
        self.retry_after = retry_after

    @property
    def transient(self) -> bool:
        return self.status in TRANSIENT

    @property
    def key_problem(self) -> bool:
        return self.status in (401, 402, 403, 429)


def _retry_after(value: str | None) -> float | None:
    try:
        return max(0.0, min(3600.0, float(value))) if value else None
    except ValueError:
        return None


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
        elif self.last_used in keys:          # stick with the key that worked last
            keys.remove(self.last_used)
            keys.insert(0, self.last_used)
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

    def ready_in(self) -> float | None:
        """Seconds until a cooling (rate-limited) key can be used again; None if no key will come back."""
        if self.usable:
            return 0.0
        now = time.monotonic()
        waits = [self._until[k] - now for k in self.keys if k not in self._dead and self._until.get(k, 0) > now]
        return max(0.0, min(waits)) if waits else None


class Health:
    """Circuit breaker + latency for one provider."""

    def __init__(self):
        self.fails = 0
        self.open_until = 0.0
        self.ttft: float | None = None      # smoothed seconds to first token
        self.ok = 0
        self.errors = 0
        self.last_error = ""

    @property
    def closed(self) -> bool:
        return self.open_until <= time.monotonic()

    def success(self, ttft: float | None) -> None:
        self.fails = 0
        self.open_until = 0.0
        self.ok += 1
        if ttft is not None:
            self.ttft = ttft if self.ttft is None else 0.7 * self.ttft + 0.3 * ttft

    def failure(self, exc: CloudError) -> None:
        self.errors += 1
        self.last_error = str(exc)[:200]
        if exc.key_problem:
            return                          # the key pool handles these
        self.fails += 1
        self.open_until = time.monotonic() + min(300.0, 10.0 * 2 ** (self.fails - 1))

    def status(self) -> dict:
        return {"healthy": self.closed, "consecutive_failures": self.fails,
                "retry_in": max(0, int(self.open_until - time.monotonic())),
                "ttft_s": None if self.ttft is None else round(self.ttft, 2),
                "ok": self.ok, "errors": self.errors, "last_error": self.last_error}


def to_openai_messages(messages: list[dict], gemini: bool = False) -> list[dict]:
    """gemini: send back Gemini 3's thought signatures on tool calls (it rejects a turn without them; calls made by
    another provider after a failover get Google's documented placeholder)."""
    out: list[dict] = []
    pending: list[str] = []
    for m in messages:
        role = m.get("role")
        if role == "assistant" and m.get("tool_calls"):
            calls, ids = [], []
            for i, c in enumerate(m["tool_calls"]):
                fn = c.get("function", c)
                args = fn.get("arguments", {})
                cid = c.get("id") or f"call_{len(out)}_{i}"
                ids.append(cid)
                calls.append({"id": cid, "type": "function",
                              "function": {"name": fn.get("name", ""),
                                           "arguments": args if isinstance(args, str) else json.dumps(args)}})
                if gemini:
                    calls[-1]["extra_content"] = c.get("extra_content") or {
                        "google": {"thought_signature": "skip_thought_signature_validator"}}
            out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": calls})
            pending = ids
        elif role == "tool":
            cid = m.get("tool_call_id")
            if cid in pending:
                pending.remove(cid)
            else:
                cid = pending.pop(0) if pending else "call_0"
            out.append({"role": "tool", "tool_call_id": cid, "content": str(m.get("content", ""))})
        elif isinstance(m.get("content"), list):
            out.append({"role": role, "content": m["content"]})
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


def _sse_error(data: dict) -> CloudError:
    err = data["error"] if isinstance(data["error"], dict) else {"message": str(data["error"])}
    code = str(err.get("code", ""))
    return CloudError(str(err.get("message", "error")), int(code) if code.isdigit() else 500, json.dumps(err)[:300])


class OpenAICompatClient:
    def __init__(self, name: str, base_url: str, keys: list[str], models: list[str], required_key: bool = True,
                 headers: dict | None = None, timeout: float = 60.0, key_ids: list[str] | None = None,
                 preferred_id: str | None = None, tuning: dict | None = None):
        self.name = name
        self.base = base_url.rstrip("/")
        self.pool = KeyPool(keys, required_key, key_ids, preferred_id)
        self.models = [m for m in models if m]
        self.headers = headers or {}
        self.timeout = timeout
        self.tuning = tuning or {}
        self.health = Health()
        self._http: httpx.AsyncClient | None = None
        self.last_key: str | None = None
        self.last_model: str | None = None
        self.model_rest: dict[str, float] = {}   # model -> monotonic time it may be tried again
        self._no_max_tokens = False

    @property
    def ready(self) -> bool:
        return self.pool.usable

    async def close(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(
                timeout=httpx.Timeout(connect=8.0, read=self.timeout, write=20.0, pool=5.0),
                limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=60))
        return self._http

    async def _lines(self, method: str, url: str, headers: dict, payload: dict | None) -> AsyncIterator[str]:
        try:
            async with self._client().stream(method, url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "replace")
                    status = resp.status_code
                    if status == 400 and any(w in body.lower() for w in ("credit balance", "insufficient balance",
                                                                          "insufficient_quota", "billing")):
                        status = 402    # out of credit: rest the key like a payment error, don't retry every step
                    raise CloudError(f"{self.name} answered {resp.status_code}", status, body[:400],
                                     _retry_after(resp.headers.get("retry-after")))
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
        self.models = names[:2]
        return self.models

    def _rest_model(self, model: str, models: list[str], exc: CloudError, text: str) -> bool:
        """402 on one model (e.g. a paid OpenRouter model while free ones still work) or a 429 from the model's
        own upstream ("Provider returned error") is about that model, not the key: rest just the model, if
        another model is left to try."""
        per_model = exc.status == 402 or (exc.status == 429 and "provider returned error" in text.lower())
        now = time.monotonic()
        others = [m for m in models if m != model and self.model_rest.get(m, 0) <= now]
        if not per_model or not others:
            return False
        self.model_rest[model] = now + (3600 if exc.status == 402 else (exc.retry_after or 60))
        log.info("%s: resting model %s (%s)", self.name, model, exc.status)
        return True

    def resting(self, model: str | None) -> bool:
        return bool(model) and self.model_rest.get(model, 0) > time.monotonic()

    def _note_failure(self, key, exc: CloudError) -> CloudError:
        if exc.status in (401, 403):
            self.pool.dead(key)
            log.warning("%s rejected key %s", self.name, mask(key))
        elif exc.status == 402:
            self.pool.cooldown(key, 3600)
            log.warning("%s key %s is out of credit", self.name, mask(key))
        elif exc.status == 429:
            self.pool.cooldown(key, exc.retry_after or 60)
            log.info("%s key %s is rate limited for %ss", self.name, mask(key), int(exc.retry_after or 60))
        return exc

    async def stream(self, messages, tools=None, options=None, models=None):
        """One provider: walk its keys and models (`models` narrows/reorders them for this call: the model dial). Gives up (raises) quickly on provider-wide trouble so the
        router can fail over; only key- and model-specific errors are retried here."""
        options = options or {}
        last: CloudError | None = None
        keys = self.pool.candidates()
        if not keys:
            raise CloudError(f"no usable key for {self.name}", 401)
        for key in keys:
            try:
                models = models or self.models or await self._discover(key)
            except CloudError as exc:
                last = self._note_failure(key, exc)
                if exc.transient:
                    raise
                continue
            next_key = False
            now = time.monotonic()
            models = [m for m in models if self.model_rest.get(m, 0) <= now] or list(models)
            for model in models:
                use_tools = tools
                for _attempt in range(3):
                    started = False
                    try:
                        async for ev in self._one(key, model, messages, use_tools, options):
                            started = True
                            yield ev
                        if key:
                            self.last_key = key
                            self.pool.last_used = key
                        self.last_model = model
                        return
                    except CloudError as exc:
                        if started:
                            raise
                        last = exc
                        text = exc.body + " " + str(exc)
                        if exc.status in (400, 404, 422) and use_tools and "tool" in text.lower():
                            use_tools = None          # this model can't take tools: ask without them
                            continue
                        if exc.status in (400, 422) and "max_tokens" in text and not self._no_max_tokens:
                            self._no_max_tokens = True
                            continue
                        if self._rest_model(model, models, exc, text):
                            break                     # only this model is out (no credit / busy upstream): next model
                        if exc.key_problem:
                            self._note_failure(key, exc)
                            next_key = True
                        elif exc.transient and not (exc.status == 503 and model != models[-1]):
                            raise                     # provider-wide: let the router move on now
                        break                         # model-specific (404 model, context length ...): next model
                if next_key:
                    break
        raise last or CloudError(f"{self.name} isn't available")

    async def _one(self, key, model, messages, tools, options) -> AsyncIterator[dict]:
        payload = {"model": model, "messages": to_openai_messages(messages, gemini=self.name == "gemini"), "stream": True,
                   "temperature": options.get("temperature", 0.3)}
        if not self._no_max_tokens:
            payload["max_tokens"] = int(options.get("num_predict") or self.tuning.get("max_tokens", 4096))
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream", **self.headers}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        first_deadline = float(self.tuning.get("first_token_seconds", 25))
        stall = float(self.tuning.get("stall_seconds", 45))
        t0 = time.monotonic()
        ttft: float | None = None
        calls: dict[int, dict] = {}
        tokens = 0
        usage_tokens = None
        got_any = False
        log.info("LLM_REQUEST %s/%s tools=%d msgs=%d", self.name, model, len(tools or []), len(messages))
        lines = self._lines("POST", self.base + "/chat/completions", headers, payload).__aiter__()
        try:
            while True:
                wait = stall if got_any else max(0.5, first_deadline - (time.monotonic() - t0))
                try:
                    line = await asyncio.wait_for(lines.__anext__(), wait)
                except StopAsyncIteration:
                    break
                except asyncio.TimeoutError:
                    if got_any:
                        raise CloudError(f"{self.name} went silent mid-answer ({int(stall)}s)", 504) from None
                    raise CloudError(f"{self.name} didn't start answering within {int(first_deadline)}s", 504) from None
                line = line.strip()
                if not line.startswith("data:"):
                    continue                  # keep-alive comments (": OPENROUTER PROCESSING") don't count
                body = line[5:].strip()
                if body == "[DONE]":
                    break
                try:
                    data = json.loads(body)
                except json.JSONDecodeError:
                    continue
                if "error" in data:
                    raise _sse_error(data)
                if data.get("usage"):
                    usage_tokens = data["usage"].get("completion_tokens") or usage_tokens
                choice = (data.get("choices") or [{}])[0]
                delta = choice.get("delta") or choice.get("message") or {}
                for tc in delta.get("tool_calls") or []:
                    slot = calls.setdefault(tc.get("index", len(calls)), {"id": "", "name": "", "args": ""})
                    if tc.get("extra_content"):
                        slot["extra"] = tc["extra_content"]
                    fn = tc.get("function") or {}
                    slot["id"] = slot["id"] or tc.get("id") or ""
                    slot["name"] += fn.get("name") or ""
                    args = fn.get("arguments")
                    slot["args"] += args if isinstance(args, str) else (json.dumps(args) if args else "")
                    if not got_any:
                        got_any, ttft = True, time.monotonic() - t0
                piece = delta.get("content") or ""
                if piece:
                    if not got_any:
                        got_any, ttft = True, time.monotonic() - t0
                    tokens += 1
                    yield {"content": piece, "tool_calls": None, "stats": None}
        finally:
            await lines.aclose()
        final = []
        for i, slot in sorted(calls.items()):
            if not slot["name"]:
                continue
            args, err = parse_args(slot["args"])
            if err:
                log.warning("%s sent bad arguments for %s: %s", self.name, slot["name"], err)
            final.append({"id": slot["id"] or f"call_{int(t0 * 1000) % 10_000_000}_{i}",
                          "function": {"name": slot["name"], "arguments": args}})
            if slot.get("extra"):
                final[-1]["extra_content"] = slot["extra"]
        if not got_any:
            raise CloudError(f"{self.name} sent an empty answer", 502)
        total = time.monotonic() - t0
        self.health.success(ttft)
        log.info("LLM_DONE %s/%s ttft=%.2fs total=%.2fs", self.name, model, ttft or 0, total)
        n = usage_tokens or tokens
        yield {"content": "", "tool_calls": final or None,
               "stats": {"tokens": n, "tok_per_s": round(n / total, 1) if total > 0 else None,
                         "load_s": round(ttft or 0, 2), "total_s": round(total, 1),
                         "provider": self.name, "model": model}}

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
            for candidate in model_chain:
                try:
                    return await self._one_image(key, candidate, [message])
                except CloudError as exc:
                    last = exc
                    if exc.key_problem:
                        self._note_failure(key, exc)
                        break
        raise last or CloudError(f"{self.name} couldn't answer with any vision model")

    async def _one_image(self, key, model, messages) -> str:
        payload = {"model": model, "messages": messages, "max_tokens": 800, "temperature": 0.2, "stream": True}
        headers = {"Content-Type": "application/json", **self.headers}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        parts: list[str] = []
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
                raise _sse_error(data)
            choice = (data.get("choices") or [{}])[0]
            parts.append((choice.get("delta") or choice.get("message") or {}).get("content") or "")
        answer = "".join(parts).strip()
        if not answer:
            raise CloudError(f"{self.name} returned no answer for '{model}'")
        if key:
            self.last_key = key
            self.pool.last_used = key
        return answer


def _overlap(done: str, new: str) -> int:
    """How many leading chars of `new` repeat the end of `done` (a resumed answer often restarts a sentence)."""
    tail = done[-400:]
    for k in range(min(len(tail), len(new)), 7, -1):
        if tail.endswith(new[:k]):
            return k
    stripped = new.lstrip()
    if len(stripped) >= 24 and stripped[:24] in tail:     # restarted further back: drop the repeated run
        start = tail.rfind(stripped[:24])
        k = len(tail) - start
        if stripped[:k] == tail[start:]:
            return len(new) - len(stripped) + k
    return 0


def _resume_messages(messages: list[dict], partial: str) -> list[dict]:
    return messages + [
        {"role": "assistant", "content": partial},
        {"role": "user", "content": (
            "[System: your answer above was cut off by a connection problem. Continue it from exactly where it "
            "stopped - do not repeat any of it, do not apologise or mention the interruption; just output the "
            "rest (and any tool calls you still need).]")},
    ]


class BrainRouter:
    def __init__(self, cfg: dict):
        self.cloud_cfg = cfg["cloud"]
        self.providers: list[OpenAICompatClient] = []
        self.last_provider: str | None = None
        self.failovers = 0
        self._headers = {"X-Title": cfg.get("agent_name", "Companion"), "HTTP-Referer": "https://nova.local"}
        self._timeout = float(self.cloud_cfg.get("timeout_seconds", 60))
        if not self.cloud_cfg.get("enabled", True):
            return
        for name in self.cloud_cfg.get("order", []):
            provider = self._make_provider(name)
            if provider is not None:
                self.providers.append(provider)

    def _tuning(self) -> dict:
        c = self.cloud_cfg
        return {"max_tokens": c.get("max_tokens", 4096), "first_token_seconds": c.get("first_token_seconds", 25),
                "stall_seconds": c.get("stall_seconds", 45)}

    def _entries(self, name: str) -> list[tuple[str, str]]:
        entries = env_key_entries(name.upper())
        if name == "gemini" and len(entries) > 1:
            entries = entries[1:]          # the first Gemini key belongs to the live voice
        return entries

    def _make_provider(self, name):
        pc = {**DEFAULTS.get(name, {}), **{k: v for k, v in (self.cloud_cfg.get(name) or {}).items() if v}}
        entries = self._entries(name)
        keyless = bool(pc.get("keyless")) or name == "pollinations"
        if not pc.get("base_url") or (not entries and not keyless):
            return None
        preferences = self.cloud_cfg.get("key_preferences") or {}
        return OpenAICompatClient(
            name, pc["base_url"], [key for _label, key in entries],
            list(pc.get("models") or []), required_key=not keyless,
            headers=self._headers if name == "openrouter" else None, timeout=self._timeout,
            key_ids=[label for label, _key in entries], preferred_id=preferences.get(name), tuning=self._tuning())

    def sync_keys(self) -> None:
        if not self.cloud_cfg.get("enabled", True):
            return
        by_name = {provider.name: provider for provider in self.providers}
        refreshed = []
        for name in self.cloud_cfg.get("order", []):
            provider = by_name.get(name)
            if provider is None:
                provider = self._make_provider(name)
            else:
                entries = self._entries(name)
                preference = (self.cloud_cfg.get("key_preferences") or {}).get(name)
                provider.pool.replace([key for _label, key in entries],
                                      [label for label, _key in entries], preference)
                provider.tuning = self._tuning()
            if provider is not None:
                refreshed.append(provider)
        self.providers = refreshed

    def key_status(self) -> list[dict]:
        statuses = []
        active = self.last_provider
        by_name = {p.name: p for p in self.providers}
        for provider in self.providers:
            statuses.append({"provider": provider.name, "active": provider.name == active,
                             "health": provider.health.status(), "model": provider.last_model,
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
        statuses.append({"provider": "gemini-voice", "active": False,
                         "keys": gemini_pool().status(preferences.get("gemini"))})
        return statuses

    def health(self) -> list[dict]:
        return [{"provider": p.name, "ready": p.ready, **p.health.status()} for p in self.providers]

    @property
    def provider_names(self) -> list[str]:
        return [p.name for p in self.providers]

    async def ensure(self, allow_cloud: bool = True) -> tuple[bool, str | None, str | None]:
        if not self.cloud_cfg.get("enabled", True):
            return False, None, "The online brain is switched off in config.json (cloud.enabled), and there is no local brain any more."
        if not self.providers:
            return False, None, ("No online brain is set up. Add DEEPSEEK_API_KEY=... or OPENROUTER_API_KEY_1=... "
                                 "(or another provider key) to the .env file and restart me.")
        if not allow_cloud:
            return False, None, "The online brain is switched off. Right-click me and turn it back on to chat."
        if any(p.ready for p in self.providers):
            return True, CLOUD, None
        return False, None, ("None of my online brains can be used right now (keys rejected or out of credit). "
                             "Run python tools/test_brains.py to see which one needs attention.")

    def set_models(self, name: str, models: list[str]) -> None:
        for provider in self.providers:
            if provider.name == name:
                provider.models = [m for m in models if m]

    def _models_for(self, provider, route) -> list[str] | None:
        """The models this provider may use for a call routed to `route.tier` (wanted tier first)."""
        if route is None or not provider.models:
            return None
        hit = [m for m in provider.models if tier_of(provider.name, m, self.cloud_cfg) == route.tier]
        if route.strict:
            return hit
        return hit + [m for m in provider.models if m not in hit]

    def _has_tier(self, provider, route) -> bool:
        if provider.models:
            return any(tier_of(provider.name, m, self.cloud_cfg) == route.tier
                       and not getattr(provider, "resting", lambda _m: False)(m)
                       for m in provider.models)
        return tier_of(provider.name, None, self.cloud_cfg) == route.tier

    def _ordered(self, route=None) -> list[OpenAICompatClient]:
        base = self._ordered_all()
        if route is None:
            return base
        first = [p for p in base if self._has_tier(p, route)]
        if route.strict:
            return first
        return first + [p for p in base if p not in first]

    def tier_available(self, tier: str) -> bool:
        from brain.routing import Route
        r = Route("chat", tier, True)
        return any(self._has_tier(p, r) for p in self.providers if p.ready)

    def _ordered_all(self) -> list[OpenAICompatClient]:
        ready = [p for p in self.providers if p.ready]
        only = self.cloud_cfg.get("only")
        if only and any(p.name == only for p in ready):
            ready = [p for p in ready if p.name == only]      # "Use only ..." (falls back if that one is down)
        healthy = [p for p in ready if p.health.closed]
        if self.cloud_cfg.get("prefer_fastest"):
            healthy.sort(key=lambda p: p.health.ttft if p.health.ttft is not None else 99)
        resting = sorted((p for p in ready if not p.health.closed), key=lambda p: p.health.open_until)
        return healthy + resting       # resting providers are a last resort, not skipped

    async def _pump(self, provider, messages, tools, options, queue: asyncio.Queue, delay: float, models=None) -> None:
        try:
            if delay:
                await asyncio.sleep(delay)
            async for ev in provider.stream(messages, tools, options, models=models):
                await queue.put((provider, "event", ev))
            await queue.put((provider, "done", None))
        except asyncio.CancelledError:
            raise
        except CloudError as exc:
            await queue.put((provider, "error", exc))
        except Exception as exc:  # never let one provider's bug end the turn
            log.exception("provider %s crashed", provider.name)
            await queue.put((provider, "error", CloudError(f"{provider.name} failed ({type(exc).__name__})", 500)))

    async def stream_chat(self, model, messages, tools=None, options=None, route=None):
        """_stream_chat, plus: when every provider is briefly rate-limited, wait for the first one to cool down
        (up to cloud.rate_wait seconds, default 75) instead of failing the whole task."""
        cap = float(self.cloud_cfg.get("rate_wait", 75))
        for attempt in range(3):
            started = False
            try:
                async for ev in self._stream_chat(model, messages, tools, options, route):
                    started = True
                    yield ev
                return
            except BrainError:
                if started or attempt == 2:
                    raise
                waits = [w for w in (p.pool.ready_in() for p in self.providers) if w is not None]
                if not waits or min(waits) > cap:
                    raise
                wait = max(2.0, min(waits) + 1)
                for p in self.providers:            # a provider resting only because of the 429 may answer again
                    if p.pool.ready_in() is not None and p.pool.ready_in() <= wait:
                        p.health.open_until = 0.0
                yield {"notice": f"Every model is rate-limited right now; waiting {int(wait)}s and trying again.",
                       "content": "", "tool_calls": None, "stats": None}
                await asyncio.sleep(wait)

    async def _stream_chat(self, model, messages, tools=None, options=None, route=None):
        """Stream one answer, failing over between providers without the caller noticing.
        `route` (brain.routing.Route) picks the model tier: wanted tier first, the other only as a fallback
        (never when route.strict). Events: {"content", "tool_calls", "stats"} and, on failover, {"notice": text}."""
        hedge_after = float(self.cloud_cfg.get("hedge_seconds", 6))
        max_retries = int(self.cloud_cfg.get("retries", 2))
        pending = self._ordered(route)
        if not pending:
            if route is not None and route.strict:
                raise BrainError("The model dial is on Free, but no free model is ready. Add a free provider "
                                 "(Gemini, Groq, OpenRouter :free models ...) in Settings, or turn the dial up.")
            raise BrainError("I couldn't reach an online brain (no provider has a usable key).")
        retries: dict[str, int] = {}
        reasons: list[str] = []
        partial = ""
        resumes = 0
        while True:
            msgs = _resume_messages(messages, partial) if partial else messages
            resuming = bool(partial)
            queue: asyncio.Queue = asyncio.Queue()
            tasks: dict[str, asyncio.Task] = {}
            winner: OpenAICompatClient | None = None
            hedged = False
            head = ""                      # start of a resumed answer, held back until overlap is known
            head_done = not resuming

            def launch() -> bool:
                while pending:
                    p = pending.pop(0)
                    if p.name in tasks or not p.ready:
                        continue
                    delay = 0.5 * retries.get(p.name, 0) + (random.random() * 0.3 if retries.get(p.name) else 0)
                    tasks[p.name] = asyncio.create_task(self._pump(p, msgs, tools, options, queue, delay,
                                                                   self._models_for(p, route)))
                    return True
                return False

            if not launch():
                raise BrainError("I couldn't reach an online brain (" + "; ".join(reasons or ["none ready"]) + ").")
            broke = False
            try:
                while True:
                    can_hedge = winner is None and not hedged and hedge_after > 0 and pending
                    try:
                        provider, kind, payload = await asyncio.wait_for(queue.get(), hedge_after if can_hedge else None)
                    except asyncio.TimeoutError:
                        hedged = True
                        if launch():
                            log.info("hedging: %s is slow, asking the next brain too", ", ".join(tasks))
                        continue
                    if winner is not None and provider is not winner:
                        continue
                    if kind == "error":
                        exc: CloudError = payload
                        provider.health.failure(exc)
                        reasons.append(f"{provider.name}: {exc}")
                        log.warning("online brain %s failed: %s", provider.name, exc)
                        tasks.pop(provider.name, None)
                        if exc.transient and retries.get(provider.name, 0) < max_retries:
                            retries[provider.name] = retries.get(provider.name, 0) + 1
                            pending.append(provider)          # retry it after the others
                        if provider is winner:
                            broke = True
                            break
                        if not tasks and not launch():
                            raise BrainError("I couldn't reach an online brain (" + "; ".join(reasons[-6:]) + ").")
                        continue
                    if kind == "done":
                        if not head_done and head:
                            yield {"content": head[_overlap(partial, head):], "tool_calls": None, "stats": None}
                        return
                    # an event
                    if winner is None:
                        winner = provider
                        self.last_provider = provider.name
                        for name, task in list(tasks.items()):
                            if name != provider.name:
                                task.cancel()
                        if resuming or reasons:
                            self.failovers += 1
                            log.info("failover: continuing on %s", provider.name)
                    ev = payload
                    piece = ev.get("content") or ""
                    if not head_done:
                        head += piece
                        if len(head) < 60 and not ev.get("tool_calls") and not ev.get("stats"):
                            continue
                        piece, head_done = head[_overlap(partial, head):], True
                        ev = {**ev, "content": piece}
                    partial += piece
                    if ev.get("stats"):
                        ev["stats"] = {**ev["stats"], "failovers": len(reasons)}
                    yield ev
            finally:
                for task in tasks.values():
                    task.cancel()
            if broke:
                resumes += 1
                if resumes > 4:
                    raise BrainError("My online brains keep dropping out mid-answer (" + "; ".join(reasons[-4:]) + ").")
                pending = [p for p in self._ordered(route) if p is not winner] + [p for p in pending if p is winner]
                if not partial:
                    continue
                yield {"content": "", "tool_calls": None, "stats": None,
                       "notice": f"{winner.name} dropped mid-answer - carrying on with another brain."}

    async def chat_once(self, model, messages, **options):
        parts = []
        async for ev in self.stream_chat(model, messages, None, options):
            parts.append(ev.get("content") or "")
        return "".join(parts)

    async def ask_image(self, question: str, image_jpeg: bytes, model: str | None = None) -> str:
        """Ask any vision-capable provider (in cloud.order) about an image."""
        if not self.providers:
            raise BrainError("No online vision provider is configured. Add OPENROUTER_API_KEY to .env, "
                             "or set GEMINI_API_KEY for the built-in fallback.")
        reasons: list[str] = []
        for provider in self._ordered():
            if provider.name not in VISION_PROVIDERS:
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
        raise BrainError("I couldn't describe the picture with any online brain. (" + "; ".join(reasons or ["no vision provider"]) + ")")

    async def close(self) -> None:
        for p in self.providers:
            await p.close()
