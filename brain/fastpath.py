"""Instant commands that don't need the language model at all.

Saves several seconds on a CPU-only PC: "open notepad" is just done.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from brain import timeparse

SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com", "gmail": "https://mail.google.com",
    "github": "https://github.com", "facebook": "https://www.facebook.com", "twitter": "https://x.com",
    "whatsapp web": "https://web.whatsapp.com", "maps": "https://maps.google.com",
}


_VOCAB = ["screen", "screenshot", "terminal", "console", "window", "windows", "error", "errors", "message",
          "warning", "look", "open", "launch", "start", "remind", "reminder", "timer", "folder", "volume", "mute",
          "unmute", "describe", "camera", "explain", "check", "read", "show", "monitor", "wearing", "remember",
          "forget", "skills", "routine", "notepad", "calculator", "explorer", "screens", "problem", "powershell", "close",
          "quit", "terminate"]
_VOCAB_SET = set(_VOCAB)


def fix_typos(text: str) -> str:
    """Repairs small typos in command words ('sceen' -> 'screen'). Names and other words are left alone."""
    out = []
    for w in text.split(" "):
        core = w.strip("?!.,;:'\"")
        low = core.lower()
        # only longer words, and never a word that already is (or starts like) a command word:
        # "time", "times", "ready" are real words and must stay as they are
        if (len(low) >= 5 and low not in _VOCAB_SET
                and not any(low.startswith(v) or v.startswith(low) for v in _VOCAB)):
            hit = difflib.get_close_matches(low, _VOCAB, n=1, cutoff=0.84)
            if hit and hit[0][0] == low[0]:
                fixed = hit[0].capitalize() if core[:1].isupper() else hit[0]
                w = w.replace(core, fixed, 1)
        out.append(w)
    return " ".join(out)


@dataclass
class FastMatch:
    tool: str
    args: dict
    then_llm: bool = False   # hand the tool's result to the language model to explain


def _normalize(text: str, agent_name: str, lower: bool = True) -> str:
    """Strip politeness/greeting words. lower=False keeps the user's capital letters (for memories)."""
    t = text.strip()
    if lower:
        t = t.lower()
    f = re.I
    t = re.sub(r"[?!.,]+$", "", t).strip()
    if agent_name:
        t = re.sub(rf"^(?:hey|hi|ok|okay)[, ]+{re.escape(agent_name)}[, ]*", "", t, flags=f)
        t = re.sub(rf"^{re.escape(agent_name)}[, ]+", "", t, flags=f)
    t = re.sub(r"^(?:please|kindly)\s+", "", t, flags=f)
    t = re.sub(r"^(?:can|could|would|will) you\s+", "", t, flags=f)
    t = re.sub(r"^(?:please|kindly)\s+", "", t, flags=f)
    t = re.sub(r"^i (?:want|need) (?:you )?to\s+", "", t, flags=f)
    t = re.sub(r"\s+(?:please|for me|now|right now)$", "", t, flags=f)
    return t.strip()


_WHERE = r"\b(?:terminal|console|screen|window|powershell|cmd|command prompt)\b"
_WHAT = r"\b(?:error|errors|message|warning|says?|saying|mean|means|output|wrong|problem|failed|failing|fail)\b"


def _screen_question(t: str) -> bool:
    """'what's the error on the terminal about?' and similar: needs a real look at the screen."""
    words = t.split()
    if len(words) > 22:
        return False
    if re.match(r"^(?:what(?:'s|s| is| does)|explain|read|summari[sz]e|tell me)\s+(?:me\s+)?(?:this|that|the|my)\s+"
                r"(?:error|message|warning|output|text|page)\b", t) and not re.search(r"\b(?:in|from)\s+(?:my\s+)?code\b", t):
        return True
    if t in ("what does this say", "what does that say", "what does it say", "read this", "read that"):
        return True
    if (re.search(r"\b(?:screen|monitor)\b", t)
            and not re.search(r"screen ?(?:time|saver|shot|share|sharing|record\w*)", t)
            and re.match(r"^(?:look|see|check|read|tell|what|whats|show|can you|could you|do you|is there|watch|"
                         r"describe|take a look|have a look|are you able)\b", t)):
        return True
    return bool(re.match(r"^(?:what|whats|why|how|explain|tell|read|help|can you|is there|check)\b", t)
                and re.search(_WHERE, t) and re.search(_WHAT, t))


def match(text: str, agent_name: str = "") -> FastMatch | None:
    t = _normalize(fix_typos(text), agent_name)
    o = _normalize(text, agent_name, lower=False)   # the user's own words and capitals (names, reminders)
    if re.match(r"^(?:describe|show me)\s+(?:my\s+|the\s+)?screen$", t) or re.match(
            r"^what does (?:my\s+|the\s+)?screen look like$", t):
        return FastMatch("describe_screen", {})
    if _screen_question(t):
        return FastMatch("read_screen", {}, then_llm=True)
    if not t or (len(t.split()) > 8 and not re.match(
            r"^(?:remember|don't forget|do not forget|remind me|set (?:a |an )?(?:reminder|timer)|reminder\b)", t)):
        return None

    m = re.match(r"^(?:turn (?:the )?volume (up|down)|volume (up|down)|turn it (up|down))$", t)
    if m:
        d = next(g for g in m.groups() if g)
        return FastMatch("media_control", {"action": f"volume_{d}", "steps": 5})
    if t in ("louder", "make it louder", "turn it louder"):
        return FastMatch("media_control", {"action": "volume_up", "steps": 5})
    if t in ("quieter", "softer", "make it quieter", "make it softer"):
        return FastMatch("media_control", {"action": "volume_down", "steps": 5})
    if re.match(r"^(?:mute|unmute)(?: (?:the )?(?:sound|volume|audio|computer|pc))?$", t):
        return FastMatch("media_control", {"action": "mute"})
    if re.match(r"^(?:pause|resume|unpause|play)(?: (?:the )?(?:music|song|songs|video|media|playback))?$", t):
        return FastMatch("media_control", {"action": "play_pause"})
    if re.match(r"^(?:next|skip)(?: (?:the )?(?:song|track))?$", t):
        return FastMatch("media_control", {"action": "next"})
    if re.match(r"^(?:previous|prev|go back)(?: (?:the )?(?:song|track))$", t):
        return FastMatch("media_control", {"action": "previous"})

    if re.match(r"^what(?:'s|s| is)?(?: the)?(?: current)? (?:time|date|day)\b.*$", t) or t in (
        "what time is it", "what's the time", "what is the time", "the time", "the date", "what day is it"):
        return FastMatch("get_datetime", {})

    if re.search(r"\b(?:pc|computer|laptop)\b.*\b(?:slow|lagging|laggy|sluggish)\b", t) or re.search(
        r"\b(?:cpu|ram|memory)\b.*\b(?:usage|using|use)\b", t) or t in ("system info", "how is my pc doing"):
        return FastMatch("system_info", {})

    # ---- reminders & timers
    remind_re = r"^(?:remind me|set (?:a |an )?reminder(?: for me)?|reminder)\s*(.*)$"
    m = re.match(remind_re, o, re.I) or re.match(remind_re, _normalize(fix_typos(text), agent_name, lower=False), re.I)
    if m:
        rest = m.group(1).strip()
        sp = timeparse.split_reminder_ex(rest) if rest else None
        if sp:
            return FastMatch("set_reminder", {"text": sp[0], "when": sp[1], "lead": sp[2]})
        rest = re.sub(r"^(?:me\s+)?(?:to|that|about|of)\s+", "", rest, flags=re.I)
        return FastMatch("set_reminder", {"text": rest, "when": "", "lead": "to" if rest else ""})
    if re.search(r"\btimer\b", t) and re.match(r"^(?:set|start|create|begin)\b|^timer\b|^\d", t):
        secs = timeparse.duration_seconds(t)
        if secs:
            mins = secs / 60
            pretty = f"{mins:g} minute" if secs % 60 == 0 and mins < 120 else f"{secs / 3600:g} hour" if secs >= 3600 \
                else f"{int(secs)} second"
            return FastMatch("set_reminder", {"text": f"Your {pretty} timer is up", "when": f"in {int(secs)} seconds",
                                              "kind": "timer"})
    if (re.match(r"^(?:what|which)\s+(?:reminders?|timers?)(?:\s+(?:do i have|are (?:set|pending|there)))?$", t)
            or re.match(r"^(?:list|show)(?:\s+me)?(?:\s+my|\s+all)?\s+(?:reminders|timers)$", t)):
        return FastMatch("list_reminders", {})
    m = re.match(r"^(?:cancel|delete|remove|clear)\s+(?:all\s+)?(?:of\s+)?(?:my\s+)?(?:the\s+)?(reminders?|timers?)$", t)
    if m:
        return FastMatch("cancel_reminder", {"query": m.group(1)})
    m = re.match(r"^(?:cancel|delete|remove)\s+(?:the\s+)?(?:my\s+)?(?:reminder|timer)\s+(?:about|to|for|that)?\s*(.+)$", t)
    if m:
        return FastMatch("cancel_reminder", {"query": m.group(1).strip()})

    # ---- memory
    m = re.match(r"^(?:my name is|call me|you can call me|i(?:'m| am) called)\s+"
                 r"(?!later|back|tomorrow|tonight|now|soon|maybe|if|when|at|on)([a-z][a-z .'-]{0,30})$", o, re.I)
    if m:
        return FastMatch("remember", {"text": f"The user's name is {m.group(1).strip().title()}."})
    if re.match(r"^(?:what do you (?:remember|know)(?: about me)?|what have you learned about me|"
                r"what do you know about me)$", t):
        return FastMatch("recall", {"query": ""})
    m = re.match(r"^forget\s+(?:everything|all)(?:\s+about me)?$", t)
    if m:
        return FastMatch("forget", {"query": "__all__"})
    m = re.match(r"^forget\s+(?:about\s+|that\s+)?(.+)$", o, re.I)
    if m and not m.group(1).lower().startswith("it"):
        return FastMatch("forget", {"query": m.group(1).strip()})
    m = re.match(r"^(?:remember|don't forget|do not forget)(?:\s+that)?\s+(.+)$", o, re.I)
    if m and not m.group(1).lower().startswith("to "):
        return FastMatch("remember", {"text": m.group(1).strip()})

    # ---- screen & camera
    if (re.match(r"^(?:look at|read|check|scan|see)\s+(?:my\s+|the\s+)?screen$", t)
            or re.match(r"^what(?:'s| is)\s+(?:on|up on)\s+(?:my\s+|the\s+)?screen$", t)
            or t in ("what am i looking at", "what am i working on", "what am i doing")):
        return FastMatch("read_screen", {}, then_llm=True)
    if re.match(r"^(?:describe|show me)\s+(?:my\s+|the\s+)?screen$", t) or re.match(
            r"^what does (?:my\s+|the\s+)?screen look like$", t):
        return FastMatch("describe_screen", {})
    if (re.match(r"^(?:which|what)\s+(?:app|window|program)\s+(?:am i (?:using|in)|is (?:this|open|active|in front))$", t)
            or re.match(r"^what(?:'s| is)\s+(?:my\s+)?(?:active|current)\s+(?:app|window)$", t)):
        return FastMatch("active_window", {})
    if re.match(r"^(?:take\s+(?:a\s+)?)?screenshot$", t):
        return FastMatch("save_screenshot", {})
    cam = {
        r"^what am i wearing$": "Describe what the person in the picture is wearing.",
        r"^(?:look at me|how do i look)$": "Describe the person in the picture and what they are doing.",
        r"^what(?:'s| is) in my hand$": "What is the person holding in their hand?",
        r"^(?:what do you see|look around|what(?:'s| is) (?:in front of|around) (?:me|you))$":
            "Describe what you see in this picture.",
    }
    for pattern, question in cam.items():
        if re.match(pattern, t):
            return FastMatch("look_with_camera", {"question": question})

    # ---- searching the drives / looking inside a folder (the app asks before it goes outside the usual folders)
    drv = r"(?:drive\s+([a-z])\b|\b([a-z])\s+drive|\b([a-z]):)"
    m = re.match(rf"^(?:find|search for|look for|locate|search)\s+(?:the\s+|my\s+)?(?:folder|directory)\s+"
                 rf"(?:named\s+|called\s+)?(.+?)(?:\s+(?:on|in|from)\s+(?:the\s+)?{drv})?$", t)
    if m:
        letter = next((g for g in m.groups()[1:] if g), "")
        return FastMatch("search_drives", {"query": m.group(1).strip(), "kind": "folder", "drive": letter})
    m = re.match(rf"^(?:search|look|find)\s+(?:in\s+|on\s+|through\s+)?(?:all\s+)?(?:of\s+)?(?:my\s+|the\s+)?"
                 rf"(?:(?:drives?|disks?|computer|pc|laptop)|{drv})\s+for\s+(?:a\s+|the\s+)?(.+)$", t)
    if m:
        letter = next((g for g in m.groups()[:3] if g), "")
        return FastMatch("search_drives", {"query": m.group(4).strip(), "kind": "any", "drive": letter})
    m = re.match(r"^(?:look (?:at|in|inside)|list|what(?:'s| is) in|check|show me what(?:'s| is) in)\s+"
                 r"(?:the\s+)?(?:my\s+)?drive\s+([a-z])$", t)
    if m:
        return FastMatch("list_folder", {"folder": f"{m.group(1).upper()}:\\"})
    m = re.match(r"^(?:look (?:at|in|inside)|list|what(?:'s| is) in|check|show me what(?:'s| is) in)\s+"
                 r"(?:the\s+)?(?:my\s+)?(?:folder|directory)\s+(?:named\s+|called\s+)?(.+)$", t)
    if m:
        return FastMatch("list_folder", {"folder": m.group(1).strip()})
    m = re.match(r"^(?:look (?:at|in|inside)|list|what(?:'s| is) in|check|show me what(?:'s| is) in)\s+"
                 r"(?:the\s+)?(?:my\s+)?(.+?)\s+(?:folder|directory)$", t)
    if m:
        return FastMatch("list_folder", {"folder": m.group(1).strip()})

    m = re.match(r"^(?:open|show|go to)\s*(?:the\s+)?(?:my\s+)?(?:folder|directory)\s+(?:named\s+|called\s+)?(.+)$", t)
    if m:
        return FastMatch("open_folder", {"path": m.group(1).strip()})
    m = re.match(r"^(?:open|show|go to)\s*(?:the\s+)?(?:my\s+)?(.+?)\s+(?:folder|directory)$", t)
    if m:
        return FastMatch("open_folder", {"path": m.group(1).strip()})
    m = re.match(r"^open\s*(?:the\s+)?(?:my\s+)?file\s+(?:named\s+|called\s+)?(.+)$", t)
    if m:
        return FastMatch("open_file", {"path": m.group(1).strip()})

    m = re.match(r"^(?:open|show|go to|fungua)\s+(?:the\s+|my\s+)?(?:drive\s+([a-z])|([a-z])\s+drive|([a-z]):\\?)$", t)
    if m:
        letter = next(g for g in m.groups() if g)
        return FastMatch("open_folder", {"path": f"{letter.upper()}:\\"})

    # ---- closing apps and windows (the app asks about unsaved changes / force close itself)
    if re.match(r"^(?:what(?:'s| is)?|which)\s+(?:apps?|windows?|programs?)\s+(?:do i have\s+|are\s+|is\s+)?(?:open|running)$", t) \
            or re.match(r"^(?:list|show)(?:\s+me)?\s+(?:my\s+|the\s+|all\s+)?(?:open\s+)?(?:apps|windows|programs)(?:\s+(?:open|running))?$", t) \
            or t in ("what's open", "what is open", "what do i have open"):
        return FastMatch("list_windows", {})
    m = re.match(r"^(?:close|quit|exit|kill|terminate|shut(?: down)?|funga|zima)\s+(?:the\s+|my\s+)?"
                 r"(?:(?:window|windows)\s+(?:called|named|titled)\s+|window\s+)(.+)$", t)
    if m:
        return FastMatch("close_window", {"title": m.group(1).strip()})
    if re.match(r"^(?:close|quit|exit|kill|terminate|shut(?: down)?|funga|zima)$", t):
        return FastMatch("close_window", {"title": ""})        # a bare "close": the app asks which window first
    m = re.match(r"^(?:close|quit|exit|kill|terminate|shut(?: down)?|funga|zima)\s+"
                 r"((?:this|that|it|the|current|active)(?:\s+(?:window|app|program|one|thing))?)$", t)
    if m:
        return FastMatch("close_window", {"title": m.group(1)})
    m = re.match(r"^(?:close|quit|exit|kill|terminate|shut(?: down)?|funga|zima)(?:\s+down)?\s+(?:the\s+|my\s+)?(.+)$", t)
    if m:
        target = m.group(1).strip()
        if re.match(r"^(?:a|an|some|file|folder|tab|tabs|door|deal|chat|conversation|reminder|timer|account|"
                    r"gap|loop|issue|ticket)\b", target) or len(target.split()) > 5:
            return None
        if re.match(r"^(?:this|that|current|active)\b", target):
            return FastMatch("close_window", {"title": target})
        return FastMatch("close_app", {"name": target})

    m = re.match(r"^(?:open|launch|start|run|fungua)(?:\s+|(?=the\b))(?:the\s+)?(?:app\s+|website\s+|site\s+)?(.+)$", t)
    if m:
        target = m.group(1).strip()
        # pronouns and vague targets ("open it", "open in my browser", "run the tests") need the agent and its context
        if re.match(r"^(?:a|an|my|some|that|this|these|those|it|its|in|on|with|them|there|here|up|the\s+(?:server|"
                    r"project|app i|site i|page|tests?|code|script|web)|file|folder|server|tests?|project|script)\b", target) \
                or re.search(r"\b(?:browser|localhost|127\.0\.0\.1|server|project|script|tests?|\.py|\.html?)\b", target) \
                or len(target.split()) > 4:
            return None
        if target in SITES:
            return FastMatch("open_url", {"url": SITES[target]})
        if re.match(r"^[\w.-]+\.(?:com|org|net|io|co|ke|app|dev|edu|gov)(?:/\S*)?$", target):
            return FastMatch("open_url", {"url": target})
        return FastMatch("open_app", {"name": target})

    m = re.match(r"^(?:find|search for|look for|locate)\s+(?:the\s+)?(?:my\s+)?(?:files?\s+)?"
                 r"(?:named\s+|called\s+)?(.+)$", t)
    if m:
        target = m.group(1).strip()
        if len(target.split()) <= 3 and not re.match(r"^(?:out|a way|me|someone|something)\b", target):
            return FastMatch("find_files", {"query": target})
    return None


# Words that suggest the user wants an action; used to decide whether to offer tools to the LLM.
ACTION_WORDS = re.compile(
    r"\b(open|launch|start|run|find|search|look for|locate|list|create|make|new|write|save|delete|remove|"
    r"trash|move|rename|volume|mute|unmute|louder|quieter|pause|resume|play|skip|next|previous|time|date|"
    r"slow|cpu|ram|memory|disk|process|folder|file|files|download|downloads|desktop|documents|install|"
    r"powershell|command|read|summari[sz]e|note|screen|window|camera|webcam|wearing|screenshot|looking|"
    r"remember|forget|memory|recall|error|errors|terminal|console|remind|reminder|timer|alarm|every|drive|drives|disk|disks|"
    r"close|quit|exit|kill|terminate|shut|funga|zima|windows)\b", re.I)


def looks_like_action(text: str) -> bool:
    return bool(ACTION_WORDS.search(text))
