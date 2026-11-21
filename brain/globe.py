"""God's Eye View bridge: lets Nova (typed chat and voice) steer the 3D globe shown in Nova's Globe tab.

The globe is God's Eye View (a separate local app, default http://localhost:4173) framed in embed mode
(?embed=1). Tools here build a "view" (camera, layers, style, map, follow, marks) and push it to every
connected Nova window as {"type": "gev_view", "view": ...}; the window posts it into the frame as
{type: 'gev:view', id, view}, which the app applies with its own actions.
"""
from __future__ import annotations

import asyncio
import json
import logging
import urllib.parse
import urllib.request

log = logging.getLogger("nova.globe")

LAYERS = ["air-quality", "ais-live-vessels", "alpr-cameras", "bikeshare", "cctv", "directions", "drone-airspace",
          "earthquakes", "fire-perimeters", "flights", "gnss-integrity", "local-dams", "local-datacenters",
          "local-firms", "military", "military-awareness", "military-installations", "news", "radio", "rail",
          "recent-imagery", "rocket-launches", "satellites", "sea-marks", "shipwrecks", "ski-pistes", "street-level",
          "telegeography-submarine-cables", "traffic", "transit", "weather-cyclones", "weather-lightning",
          "weather-radar", "weather-satellite", "wildlife-sightings", "wind"]
STYLES = ["normal", "retro", "surveillance", "thermal", "anime", "noir"]
MAPS = ["photoreal", "bing-aerial", "bing-labels", "esri-imagery", "osm"]
# words people say -> layer names
LAYER_ALIASES = {"planes": "flights", "aircraft": "flights", "plane": "flights", "flight": "flights",
                 "ships": "ais-live-vessels", "boats": "ais-live-vessels", "vessels": "ais-live-vessels",
                 "ship": "ais-live-vessels", "cameras": "cctv", "camera": "cctv", "quakes": "earthquakes",
                 "fires": "local-firms", "fire": "local-firms", "satellite": "satellites", "trains": "rail",
                 "cables": "telegeography-submarine-cables", "radar": "weather-radar", "storms": "weather-cyclones",
                 "cyclones": "weather-cyclones", "lightning": "weather-lightning", "military bases":
                 "military-installations", "launches": "rocket-launches", "buses": "transit"}
STYLE_ALIASES = {"flir": "thermal", "night vision": "surveillance", "nightvision": "surveillance", "crt": "retro",
                 "infrared": "thermal", "default": "normal"}

_senders: list = []          # (loop, async send) of each connected Nova window
_current: dict = {}          # last view, so a window that opens the tab later gets it


def register(loop, send) -> None:
    _senders.append((loop, send))


def unregister(send) -> None:
    _senders[:] = [s for s in _senders if s[1] is not send]
    if send in _viewing:
        _viewing.discard(send)
        touch()


def current() -> dict:
    return dict(_current)


def _push(view: dict) -> int:
    _current.clear()
    _current.update(view)
    sent = 0
    for loop, send in list(_senders):
        try:
            asyncio.run_coroutine_threadsafe(send({"type": "gev_view", "view": view}), loop)
            sent += 1
        except Exception as exc:          # window closed
            log.debug("globe push failed: %s", exc)
    return sent


def geocode(place: str) -> tuple[float, float, float] | None:
    """(lat, lon, size_km) for a place name, from OpenStreetMap Nominatim."""
    q = urllib.parse.urlencode({"q": place, "format": "json", "limit": 1})
    req = urllib.request.Request(f"https://nominatim.openstreetmap.org/search?{q}",
                                 headers={"User-Agent": "nova-assistant/2.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        hits = json.loads(r.read().decode("utf-8"))
    if not hits:
        return None
    h = hits[0]
    s, n, w, e = (float(x) for x in h.get("boundingbox", [0, 0, 0, 0]))
    size_km = max(abs(n - s), abs(e - w)) * 111
    return float(h["lat"]), float(h["lon"]), size_km


def _pick(value, allowed, aliases):
    if not value:
        return None
    v = str(value).strip().lower()
    v = aliases.get(v, v)
    return v if v in allowed else None


def build_view(args: dict) -> tuple[dict, str]:
    """Turn tool arguments into a God's Eye View view plus a short description of it."""
    view: dict = {}
    where = ""
    lat, lon = args.get("lat"), args.get("lon")
    alt_km = args.get("altitude_km")
    if args.get("place"):
        found = geocode(str(args["place"]))
        if not found:
            raise ValueError(f"I couldn't find a place called {args['place']!r}. Next step: try a bigger or more "
                             "specific name, or give lat and lon.")
        lat, lon, size = found
        if alt_km is None:
            alt_km = min(max(size * 1.6, 3), 12000)
        where = str(args["place"])
    if lat is not None and lon is not None:
        alt = float(alt_km if alt_km is not None else 30) * 1000
        pitch = float(args.get("pitch_deg", -90 if alt > 50000 else -45))
        view["camera"] = {"lat": float(lat), "lon": float(lon), "altitude_m": max(50.0, min(alt, 20_000_000.0)),
                          "heading_deg": float(args.get("heading_deg", 0)) % 360,
                          "pitch_deg": max(-90.0, min(pitch, 0.0))}
        where = where or f"{float(lat):.3f}, {float(lon):.3f}"
    layers, unknown = [], []
    style_word = None
    for name in args.get("layers") or []:
        if _pick(name, STYLES, STYLE_ALIASES):          # "thermal" asked for as a layer is the style
            style_word = style_word or name
            continue
        n = _pick(name, LAYERS, LAYER_ALIASES)
        (layers if n else unknown).append(n or name)
    if layers or "layers" in args:
        view["layers"] = list(dict.fromkeys(layers))
    style = _pick(args.get("style") or style_word, STYLES, STYLE_ALIASES)
    if style:
        view["style"] = style
    m = _pick(args.get("map"), MAPS, {"3d": "photoreal", "google": "photoreal", "satellite": "esri-imagery",
                                      "streets": "osm", "street map": "osm"})
    if m:
        view["map"] = m
    if args.get("follow"):
        fid = str(args["follow"]).strip()
        if fid.isdigit():                       # NORAD catalog number, e.g. 25544 is the ISS
            view["follow"] = {"kind": "satellite", "id": fid}
        elif len(fid) == 6 and all(c in "0123456789abcdefABCDEF" for c in fid):
            view["follow"] = {"kind": "aircraft", "id": fid.lower()}
        else:
            raise ValueError(f"{fid!r} isn't an aircraft ICAO address (6 hex characters, e.g. 4ca8e1) or a satellite "
                             "number (e.g. 25544 for the ISS). Next step: use the ICAO address, or just turn on flights.")
    marks = []
    for mark in args.get("pins") or []:
        marks.append({"type": "pin", "target": str(mark)})
    if marks:
        view["annotations"] = marks
    if not view:
        raise ValueError("Nothing to show. Next step: give a place (or lat and lon), layers, or a style.")
    bits = [f"over {where}" if where else "", f"layers {', '.join(view['layers'])}" if view.get("layers") else "",
            f"{style} style" if style else "", f"following {args['follow']}" if args.get("follow") else ""]
    note = f" (unknown layers left out: {', '.join(unknown)}; known: {', '.join(LAYERS)})" if unknown else ""
    return view, "; ".join(b for b in bits if b) + note


def show(args: dict) -> str:
    # keep what isn't being changed: a new place keeps the layers and style that are on
    base = current()
    view, desc = build_view(args)
    started = start()                       # turns God's Eye View on if it is off
    started = "" if started.endswith("is running.") else started + " "
    if "camera" not in view and "camera" in base:
        view["camera"] = base["camera"]
    for key in ("layers", "style", "map"):
        if key not in view and key in base:
            view[key] = base[key]
    n = _push(view)
    if not n:
        return "The globe isn't open: no Nova window is connected. Next step: open Nova's window and its Globe tab."
    return f"{started}Showing God's Eye View {desc}. The Globe tab in Nova's window now shows it."


# ------------------------------------------------------------------ power: start God's Eye View when needed, stop it when not
import atexit
import os
import subprocess
import threading
import time
from pathlib import Path

GEV_DIR = Path(os.environ.get("NOVA_GEV_DIR", str(Path.home() / "gods-eye-view")))
GEV_URL = os.environ.get("NOVA_GEV_URL", "http://localhost:4173")
IDLE_MINUTES = float(os.environ.get("NOVA_GEV_IDLE_MINUTES", "15"))

_proc: subprocess.Popen | None = None      # set only when Nova started it; Nova never stops one you started
_lock = threading.Lock()
_last_used = 0.0
_viewing: set = set()                      # Nova windows with the Globe tab showing


def is_up(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(GEV_URL + "/", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def touch() -> None:
    global _last_used
    _last_used = time.time()


def start(wait: float = 90.0) -> str:
    """Make sure God's Eye View is running; start it (npm run dev) if not."""
    global _proc
    touch()
    if is_up():
        return "God's Eye View is running."
    with _lock:
        if _proc is None or _proc.poll() is not None:
            if not (GEV_DIR / "package.json").exists():
                raise ValueError(f"God's Eye View isn't at {GEV_DIR}. Next step: set NOVA_GEV_DIR to its folder.")
            log_dir = Path(__file__).resolve().parent.parent / "logs"
            log_dir.mkdir(exist_ok=True)
            out = open(log_dir / "gods-eye-view.log", "ab")
            npm = "npm.cmd" if os.name == "nt" else "npm"
            _proc = subprocess.Popen([npm, "run", "dev", "--", "--port", GEV_URL.rsplit(":", 1)[-1].strip("/"), "--strictPort"],
                                     cwd=str(GEV_DIR), stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            log.info("Started God's Eye View (pid %s)", _proc.pid)
    end = time.time() + wait
    while time.time() < end:
        if is_up():
            _notify_power(True)
            return "Started God's Eye View."
        if _proc is not None and _proc.poll() is not None:
            raise ValueError("God's Eye View failed to start. Next step: read logs/gods-eye-view.log "
                             "(often `npm install` hasn't been run in its folder).")
        time.sleep(1)
    raise ValueError("God's Eye View is still starting after 90 seconds. Next step: try again in a moment.")


def stop(force_note: bool = True) -> str:
    global _proc
    with _lock:
        p, _proc = _proc, None
    if p is None or p.poll() is not None:
        if is_up():
            return ("God's Eye View was started outside Nova, so I left it running. Close its terminal to stop it.")
        return "God's Eye View is already off."
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        p.terminate()
    log.info("Stopped God's Eye View")
    _notify_power(False)
    return "Turned God's Eye View off."


def _notify_power(on: bool) -> None:
    for loop, send in list(_senders):
        try:
            asyncio.run_coroutine_threadsafe(send({"type": "gev_power", "on": on}), loop)
        except Exception:
            pass


def set_viewing(key, open_: bool) -> None:
    """A Nova window showed (or hid) the Globe tab."""
    (_viewing.add if open_ else _viewing.discard)(key)
    touch()
    if open_ and not is_up():
        threading.Thread(target=lambda: _safe(start), daemon=True).start()


def _safe(fn):
    try:
        fn()
    except Exception as exc:
        log.warning("God's Eye View: %s", exc)


def _idle_watch() -> None:
    while True:
        time.sleep(60)
        if _proc is not None and not _viewing and time.time() - _last_used > IDLE_MINUTES * 60:
            log.info("God's Eye View idle for %s minutes; turning it off", IDLE_MINUTES)
            _safe(stop)


threading.Thread(target=_idle_watch, daemon=True, name="gev-idle").start()
atexit.register(lambda: _proc is not None and _safe(stop))


def power(args: dict) -> str:
    return start() if args.get("on", True) else stop()
