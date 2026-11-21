"""check_page: render a web page the way a visitor sees it and report what is broken.

Runs headless Chromium (Playwright) in a child process, so it never touches Nova's visible browser or the
server's event loop. It reports facts a model cannot see by reading source: quirks mode, files that failed to
load, console errors, stylesheets that didn't apply, broken images, horizontal overflow on a phone, text that
spills out of its box, tap targets that are too small, and pasted line numbers. It saves desktop and phone
screenshots, and (when a vision model is set up) asks it to review the design against the brief.

    python -m brain.tools.pagecheck <url-or-path> <out-dir>   -> prints a JSON report
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

PROBE = r"""
() => {
  const out = {};
  out.title = document.title;
  out.quirks = document.compatMode !== 'CSS1Compat';
  out.lang = document.documentElement.lang || '';
  out.viewportMeta = !!document.querySelector('meta[name=viewport]');
  const sheets = [...document.styleSheets];
  out.stylesheets = sheets.map(s => { let n = -1; try { n = s.cssRules.length } catch (e) {} return {href: s.href || 'inline', rules: n}; });
  const body = getComputedStyle(document.body);
  out.bodyFont = body.fontFamily; out.bodyBg = body.backgroundColor; out.bodyMargin = body.margin;
  out.unstyled = body.fontFamily.replace(/["']/g,'').toLowerCase().startsWith('times') && body.margin === '8px';
  const W = document.documentElement.clientWidth;
  out.scrollWidth = document.documentElement.scrollWidth; out.viewWidth = W;
  out.pageHeight = document.documentElement.scrollHeight;
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.02; };
  const name = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList.length ? '.' + [...el.classList].slice(0,2).join('.') : '');
  const onScreen = el => { const r = el.getBoundingClientRect(); return r.right > 0 && r.bottom > 0 && r.left < W; };
  out.wider = [...document.querySelectorAll('body *')].filter(el => vis(el) && el.getBoundingClientRect().right > W + 2)
     .slice(0, 8).map(el => name(el) + ' right=' + Math.round(el.getBoundingClientRect().right));
  out.brokenImages = [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src')).slice(0, 10);
  out.clipped = [...document.querySelectorAll('h1,h2,h3,p,a,button,li,span,label')].filter(el => vis(el) &&
     (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflowX === 'hidden')).slice(0, 8).map(name);
  out.smallTargets = [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].filter(el => {
     if (!vis(el) || !onScreen(el)) return false; const r = el.getBoundingClientRect(); return r.height < 24 || r.width < 24; }).slice(0, 8)
     .map(el => name(el) + ' ' + Math.round(el.getBoundingClientRect().width) + 'x' + Math.round(el.getBoundingClientRect().height));
  // utility classes (Tailwind etc.) that the CSS never defined: class says flex/grid/hidden/absolute but the style is default
  { const want = {flex: ['display','flex'], grid: ['display','grid'], hidden: ['display','none'], 'inline-flex': ['display','inline-flex'],
      absolute: ['position','absolute'], fixed: ['position','fixed'], sticky: ['position','sticky'], 'text-center': ['textAlign','center'],
      uppercase: ['textTransform','uppercase'], italic: ['fontStyle','italic']};
    let tried = 0, missed = 0; const ex = [];
    for (const el of document.querySelectorAll('[class]')) {
      for (const c of el.classList) { const w = want[c]; if (!w) continue; tried++;
        if (getComputedStyle(el)[w[0]] !== w[1]) { missed++; if (ex.length < 4) ex.push(name(el) + ' has "' + c + '"'); } }
      if (tried >= 200) break; }
    out.utilityCss = {tried, missed, ex}; }
  const text = document.body.innerText || '';
  out.lineNumberJunk = /(^|\s)1\s+1\s+2\s+2\s+3\s+3/.test(text) || /^\s*\d+\t/m.test(document.documentElement.outerHTML.slice(0, 400));
  out.textChars = text.length;
  out.headings = [...document.querySelectorAll('h1,h2,h3')].slice(0, 14).map(h => h.tagName + ': ' + h.innerText.trim().slice(0, 80));
  out.h1Count = document.querySelectorAll('h1').length;
  out.sections = document.querySelectorAll('section,main,header,footer,nav').length;
  out.deadLinks = [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href')).filter(h => h.length > 1 && !document.getElementById(decodeURIComponent(h.slice(1)))).slice(0, 10);
  const rgba = c => { if (!c || c === 'transparent') return [0,0,0,0]; const m = c.match(/[\d.]+/g); if (!m) return null; return [+m[0], +m[1], +m[2], m.length > 3 ? +m[3] : 1]; };
  const over = (top, base) => [0,1,2].map(i => top[i]*top[3] + base[i]*(1-top[3])).concat([1]);
  const lum = c => { if (!c) return null; const [r,g,b] = c.slice(0,3).map(v => { v/=255; return v<=0.03928? v/12.92 : ((v+0.055)/1.055)**2.4; }); return 0.2126*r+0.7152*g+0.0722*b; };
  // the real backdrop: every translucent layer up the tree, composited over white (a badge with a 15% tint is not its text colour)
  const bgOf = el => { const layers = []; while (el) { const cs = getComputedStyle(el); if (cs.backgroundImage !== 'none') return null; const c = rgba(cs.backgroundColor); if (!c) return null; if (c[3] > 0) { layers.push(c); if (c[3] >= 1) break; } el = el.parentElement; } return layers.reverse().reduce((base, top) => over(top, base), [255,255,255,1]); };
  out.lowContrast = [...document.querySelectorAll('p,a,li,span,h1,h2,h3,button,label')].filter(vis).filter(onScreen).filter(el => el.childNodes.length && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
     .map(el => { const bg = bgOf(el); const fg = rgba(getComputedStyle(el).color); if (!bg || !fg) return null; const a = lum(over(fg, bg)), b = lum(bg);
       const ratio = (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05); return ratio < 3 ? name(el) + ' ' + ratio.toFixed(2) + ':1' : null; })
     .filter(Boolean).slice(0, 8);
  return out;
}
"""


def _target(url: str) -> str:
    if "://" in url:
        return url
    p = Path(url).expanduser().resolve()
    if p.is_dir():
        p = p / "index.html"
    return p.as_uri()


def run(url: str, out_dir: str) -> dict:
    from playwright.sync_api import sync_playwright
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%H%M%S")
    report: dict = {"url": _target(url), "console": [], "failed": [], "http_errors": []}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for label, vp in (("desktop", {"width": 1366, "height": 860}), ("phone", {"width": 390, "height": 844})):
                ctx = browser.new_context(viewport=vp, device_scale_factor=1, is_mobile=label == "phone", has_touch=label == "phone")
                page = ctx.new_page()
                if label == "desktop":
                    page.on("console", lambda m: m.type in ("error", "warning") and report["console"].append(f"{m.type}: {m.text}"[:300]))
                    page.on("pageerror", lambda e: report["console"].append(f"uncaught: {e}"[:300]))
                    page.on("requestfailed", lambda r: report["failed"].append(f"{r.url} ({r.failure})"[:300]))
                    page.on("response", lambda r: r.status >= 400 and report["http_errors"].append(f"{r.status} {r.url}"[:300]))
                try:
                    page.goto(report["url"], wait_until="load", timeout=30000)
                except Exception as exc:
                    report["load_error"] = str(exc)[:400]
                    ctx.close()
                    break
                try: page.wait_for_load_state("networkidle", timeout=6000)
                except Exception: pass
                page.wait_for_timeout(600)
                report[label] = page.evaluate(PROBE)
                shot = out / f"page-{label}-{stamp}.png"
                page.screenshot(path=str(shot), full_page=True if label == "phone" else False)
                report[label]["screenshot"] = str(shot)
                if label == "desktop":
                    full = out / f"page-full-{stamp}.png"
                    page.screenshot(path=str(full), full_page=True)
                    report["desktop"]["full_screenshot"] = str(full)
                ctx.close()
        finally:
            browser.close()
    report["problems"] = problems(report)
    return report


def problems(r: dict) -> list[str]:
    out = []
    if r.get("load_error"):
        return [f"The page did not load: {r['load_error']}"]
    d, m = r.get("desktop") or {}, r.get("phone") or {}
    if d.get("lineNumberJunk"): out.append("The page shows pasted line numbers (\"1 1 2 2 ...\"): the file was written from a read_file view. Rewrite it from clean source.")
    if d.get("quirks"): out.append("Quirks mode: the file does not start with <!doctype html> (often because something comes before it). Layout and CSS will be wrong.")
    if d.get("unstyled"): out.append("The page looks unstyled (browser default Times font and 8px body margin): the CSS is missing or not applied.")
    u = d.get("utilityCss") or {}
    if u.get("tried", 0) >= 5 and u.get("missed", 0) / u["tried"] > 0.6:
        out.append(f"The utility classes have no CSS ({u['missed']} of {u['tried']} checked do nothing, e.g. {'; '.join(u.get('ex', []))}): "
                   "Tailwind (or the CSS framework) is not wired into the build, so the page is effectively unstyled. "
                   "Tailwind v4 with Vite: npm i -D @tailwindcss/vite, add tailwindcss() to plugins in vite.config, and put "
                   "@import \"tailwindcss\"; in the CSS. Tailwind v4 has no `tailwindcss init`. Fix this before anything else.")
    for s in d.get("stylesheets", []):
        if s.get("rules") == 0: out.append(f"Stylesheet {s['href']} loaded but has 0 rules (empty, or an @import before other rules failed).")
    for f in r.get("failed", [])[:8]: out.append(f"Failed to load: {f}")
    for f in r.get("http_errors", [])[:8]: out.append(f"HTTP error: {f}")
    for c in r.get("console", [])[:8]: out.append(f"Console {c}")
    if d.get("brokenImages"): out.append(f"Broken images: {', '.join(map(str, d['brokenImages']))}")
    if not d.get("viewportMeta"): out.append("No <meta name=viewport>: phones will show a zoomed-out desktop page.")
    if m and m.get("scrollWidth", 0) > m.get("viewWidth", 0) + 2:
        out.append(f"Sideways scroll on a phone: content is {m['scrollWidth']}px wide in a {m['viewWidth']}px screen. Too wide: {'; '.join(m.get('wider', [])[:5])}")
    if d.get("h1Count", 1) != 1: out.append(f"The page has {d.get('h1Count')} <h1> headings (should be exactly one).")
    if d.get("deadLinks"): out.append(f"In-page links point at ids that don't exist: {', '.join(d['deadLinks'])}")
    if d.get("lowContrast"): out.append(f"Text with low contrast (<3:1): {'; '.join(d['lowContrast'][:5])}")
    if m.get("smallTargets"): out.append(f"Tap targets smaller than 24px on a phone: {'; '.join(m['smallTargets'][:5])}")
    if d.get("clipped"): out.append(f"Text cut off by its box: {', '.join(d['clipped'][:5])}")
    if d and d.get("textChars", 0) < 400: out.append(f"Very little content ({d.get('textChars')} characters of text). A real landing page needs substance in every section.")
    return out


def check(url: str, out_dir: str, timeout: float = 120) -> dict:
    """Run the check in a child process (Playwright's sync API can't share the server's threads/loop)."""
    root = Path(__file__).resolve().parents[2]
    proc = subprocess.run([sys.executable, "-m", "brain.tools.pagecheck", url, out_dir], cwd=str(root),
                          capture_output=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    text = proc.stdout.decode("utf-8", "replace").strip()
    try:
        return json.loads(text.splitlines()[-1])
    except Exception:
        err = (proc.stderr.decode("utf-8", "replace") or text)[-1500:]
        if "Executable doesn't exist" in err or "playwright install" in err:
            raise RuntimeError("Playwright's Chromium is not installed. Run: python -m playwright install chromium")
        if "No module named 'playwright'" in err:
            raise RuntimeError("Playwright is not installed. Run: pip install playwright && python -m playwright install chromium")
        raise RuntimeError(f"The page check crashed: {err}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(run(sys.argv[1], sys.argv[2])))
    except Exception as exc:
        print(json.dumps({"load_error": f"{type(exc).__name__}: {exc}"[:600], "problems": [f"The page check failed: {exc}"[:600]]}))
