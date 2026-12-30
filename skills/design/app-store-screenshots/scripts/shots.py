#!/usr/bin/env python3
"""Store screenshot toolkit: targets, new, font, shelf, board, cut, asset, render.

Needs Pillow and any Chromium browser (Chrome, Chromium, Edge, Brave or a Playwright download).
Set SHOTS_CHROME to choose one. macOS and Linux.
Page contract: see references/construction.md.
"""
import argparse, base64, fcntl, io, json, os, pathlib, re, select, shutil, signal, subprocess, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
except ImportError:
    sys.exit("Pillow is missing. Run: uv run --with pillow python <this script> ...")

HERE = pathlib.Path(__file__).resolve().parent
# name: store, CSS width, CSS height, scale, max panels, safe area in output pixels (x, y, w, h), note
TARGETS = {
    "iphone":       ("apple", 440, 956, 3, 10, None, "1320x2868, scales down to every other iPhone except Duo"),
    "ipad":         ("apple", 1032, 1376, 2, 10, None, "2064x2752, required if the app runs on iPad"),
    "duo-outer":    ("apple", 466, 678, 3, 10, None, "1398x2034, iPhone Duo closed"),
    "duo-inner":    ("apple", 669, 951, 3, 10, None, "2007x2853, iPhone Duo open"),
    "header":       ("apple", 1920, 823, 2, 1, (1097, 493, 1646, 661), "3840x1646, App Store product page header"),
    "search":       ("apple", 1920, 1280, 2, 1, (836, 765, 2168, 1030), "3840x2560, App Store search results"),
    "universal":    ("apple", 2622, 1475, 2, 1, (1921, 660, 1402, 962), "5244x2950, one file for header and search"),
    "play-phone":   ("play", 360, 640, 3, 8, None, "1080x1920, exact 9:16"),
    "play-tablet":  ("play", 1280, 720, 2, 8, None, "2560x1440, 7 and 10 inch landscape"),
    "play-fold-square": ("play", 702, 702, 3, 6, None, "2106x2106, foldable 1:1"),
    "play-fold-inner":  ("play", 896, 672, 3, 6, None, "2688x2016, foldable 4:3"),
    "play-fold-outer":  ("play", 420, 672, 3, 6, None, "1260x2016, foldable 10:16"),
    "feature":      ("play", 1024, 500, 1, 1, (156, 78, 712, 344), "1024x500, Google Play feature graphic"),
}
CREATIVE = {"header", "search", "universal", "feature"}
WINDOW = 8          # panels per capture: Chromium drops tiles without an error on wider surfaces
FULL_SET = 8        # panels in a finished App Store set; 3 or fewer is a concept draft
GAP = 0.058         # gap the store draws between panels, as a share of panel width

LINT = {
    "apple": [
        ("FAIL", r"(?:[$€£¥₫]\s?\d|\d\s?[$€£¥₫]|\d+\s?% off|\b(?:discount|half price)\b)", "price or discount (guideline 2.3.7)"),
        ("FAIL", r"\b(?:android|google play|galaxy store)\b", "another platform (guideline 2.3.10)"),
        ("FAIL", r"\b(?:editor'?s'? choice|app of the (?:day|year)|game of the (?:day|year)|apple design award)", "an Apple recognition"),
        ("FAIL", r"(?:https?://|www\.)", "a web address"),
        ("WARN", r"(?:#\s?1\b|\bnumber one\b|\bbest\b|\bmost\b)", "a claim that must be verifiable"),
    ],
    "play": [
        ("FAIL", r"(?:[$€£¥₫]\s?\d|\d\s?[$€£¥₫]|\d+\s?% off|\b(?:discount|sale|cash back)\b)", "price or promotion"),
        ("FAIL", r"(?:#\s?1\b|\bnumber one\b|\bbest\b|\btop\b|\bpopular\b|\bmillion downloads\b|app of the year)", "ranking or performance claim"),
        ("FAIL", r"\b(?:editor'?s'? choice|app store|iphone|ipad|ios|testflight)\b", "an Apple name or a store programme"),
        ("WARN", r"\b(?:free|new|download now|install now|play now|try now)\b", "wording Google asks to leave out"),
        ("WARN", r"[★⭐]", "a star rating, which counts as a testimonial"),
    ],
}


# ---------- Chrome over a pipe, no dependencies ----------

def find_chrome():
    if os.environ.get("SHOTS_CHROME"):
        return os.environ["SHOTS_CHROME"]
    for app, exe in (("Google Chrome", "Google Chrome"), ("Chromium", "Chromium"), ("Microsoft Edge", "Microsoft Edge"), ("Brave Browser", "Brave Browser")):
        p = pathlib.Path(f"/Applications/{app}.app/Contents/MacOS/{exe}")
        if p.exists():
            return str(p)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        if shutil.which(name):
            return shutil.which(name)
    # last choice: the headless shell draws blur in software and leaves faint edges in glass
    home = pathlib.Path.home()
    for root in (home / "Library/Caches/ms-playwright", home / ".cache/ms-playwright"):
        found = sorted(root.glob("chromium_headless_shell-*/*/*headless*shell*"), key=lambda p: p.stat().st_mtime)
        found = [p for p in found if p.is_file() and os.access(p, os.X_OK)]
        if found:
            return str(found[-1])
    sys.exit("No Chromium browser found. Install Chrome or set SHOTS_CHROME.")


class Chrome:
    """Chrome DevTools Protocol over --remote-debugging-pipe: Chrome reads fd 3 and writes fd 4."""

    def __enter__(self):
        self.profile = tempfile.mkdtemp(prefix="shots-")
        child_in, self.w = os.pipe()
        self.r, child_out = os.pipe()
        hi_in, hi_out = (fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 20) for fd in (child_in, child_out))
        exe = find_chrome()
        args = [exe, "--headless", "--remote-debugging-pipe", f"--user-data-dir={self.profile}", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--force-color-profile=srgb",
                "--allow-file-access-from-files", "--mute-audio", "about:blank"]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            args.insert(1, "--no-sandbox")
        null = os.devnull
        self.pid = os.posix_spawn(exe, args, os.environ, file_actions=[
            (os.POSIX_SPAWN_OPEN, 1, null, os.O_WRONLY, 0), (os.POSIX_SPAWN_OPEN, 2, null, os.O_WRONLY, 0),
            (os.POSIX_SPAWN_DUP2, hi_in, 3), (os.POSIX_SPAWN_DUP2, hi_out, 4)])
        for fd in (child_in, child_out, hi_in, hi_out):
            os.close(fd)
        self.buf, self.next, self.events, self.session = b"", 0, [], None
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        for domain in ("Page", "Runtime", "Network", "DOM", "CSS"):
            self.call(f"{domain}.enable")
        return self

    def __exit__(self, *_):
        for step in (lambda: os.kill(self.pid, signal.SIGTERM), lambda: os.waitpid(self.pid, 0),
                     lambda: os.close(self.w), lambda: os.close(self.r)):
            try:
                step()
            except OSError:
                pass
        shutil.rmtree(self.profile, ignore_errors=True)

    def read(self, deadline):
        while b"\0" not in self.buf:
            if not select.select([self.r], [], [], max(0, deadline - time.time()))[0]:
                sys.exit("Chrome did not answer in time.")
            chunk = os.read(self.r, 1 << 20)
            if not chunk:
                sys.exit("Chrome closed unexpectedly. Set SHOTS_CHROME to another browser.")
            self.buf += chunk
        raw, self.buf = self.buf.split(b"\0", 1)
        return json.loads(raw)

    def call(self, method, **params):
        self.next += 1
        msg = {"id": self.next, "method": method, "params": params}
        if self.session:
            msg["sessionId"] = self.session
        data = json.dumps(msg).encode() + b"\0"
        while data:
            data = data[os.write(self.w, data):]
        deadline = time.time() + 90
        while True:
            m = self.read(deadline)
            if m.get("id") == self.next:
                if "error" in m:
                    sys.exit(f"{method}: {m['error']['message']}")
                return m["result"]
            self.events.append(m)

    def wait(self, event):
        deadline = time.time() + 60
        while not any(e.get("method") == event for e in self.events):
            self.events.append(self.read(deadline))

    def js(self, expression):
        r = self.call("Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            sys.exit("Page script failed: " + r["exceptionDetails"].get("exception", {}).get("description", "unknown"))
        return r["result"].get("value")

    def shot(self):
        return Image.open(io.BytesIO(base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"]))).convert("RGB")


PREP = """(async () => {
  const st = document.createElement('style');
  st.textContent = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'
    + 'html.mute [data-headline],html.mute [data-copy]{visibility:hidden!important}'
    + 'html.bare :is([data-headline],[data-copy]),html.bare :is([data-headline],[data-copy]) *{-webkit-text-fill-color:transparent!important;-webkit-text-stroke:0!important;text-shadow:none!important}'
    + 'html.solo,html.solo body{background:#fff!important}html.solo .strip,html.solo .strip *{visibility:hidden!important}'
    + 'html.solo :is([data-headline],[data-copy]),html.solo :is([data-headline],[data-copy]) :not(img,svg,svg *){visibility:visible!important;opacity:1!important;filter:none!important;'
    + 'background:none!important;border-color:transparent!important;box-shadow:none!important;-webkit-text-fill-color:#000!important;-webkit-text-stroke:0!important;text-shadow:none!important}';
  document.head.append(st);
  const strip = document.querySelector('.strip');
  if (!strip) throw new Error('no .strip element, see references/construction.md');
  for (const [k, v] of Object.entries({'--w': '%(w)dpx', '--h': '%(h)dpx', '--n': %(n)d})) strip.style.setProperty(k, v);
  await Promise.all([...document.fonts].map(f => f.load().catch(() => 0)));
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.decode().catch(() => 0)));
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
})()"""

AUDIT = """(() => {
  const strip = document.querySelector('.strip'), W = %(w)d, ox = strip.getBoundingClientRect().left;
  const ctx = document.createElement('canvas').getContext('2d');
  const shown = el => { for (let e = el; e && e !== document; e = e.parentElement) { const c = getComputedStyle(e);
      if (c.display === 'none' || c.visibility === 'hidden' || +c.opacity < .02) return false } return true };
  const texts = [], walker = document.createTreeWalker(strip, NodeFilter.SHOW_TEXT), seen = new Set();
  let id = 0;
  while (walker.nextNode()) {
    const el = walker.currentNode.parentElement;
    if (!walker.currentNode.data.trim() || ['STYLE', 'SCRIPT', 'TITLE'].includes(el.tagName) || !shown(el)) continue;
    const root = el.closest('[data-headline]') || el;
    if (seen.has(root)) continue;
    seen.add(root);
    // Text nodes only: a range over the element also returns the full-width boxes of display:block lines.
    const range = document.createRange(), nodes = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), rects = [], words = [];
    const boxes = () => [...range.getClientRects()].filter(r => r.width > .5 && r.height > .5);
    while (nodes.nextNode()) {
      const node = nodes.currentNode;
      if (!node.data.trim() || !shown(node.parentElement)) continue;
      range.selectNodeContents(node); rects.push(...boxes());
      for (const m of node.data.matchAll(/\\S+/g)) { range.setStart(node, m.index); range.setEnd(node, m.index + m[0].length);
        words.push(...boxes().map(r => ({text: m[0], x0: r.left - ox, x1: r.right - ox, y0: r.top, y1: r.bottom}))) }
    }
    if (!rects.length) continue;
    const lines = [], parts = [root, ...root.querySelectorAll('*')].map(e => getComputedStyle(e)), own = getComputedStyle(el);
    ctx.font = `${own.fontStyle} ${own.fontWeight} ${own.fontSize} ${own.fontFamily}`;
    const m = ctx.measureText('H'), inset = m.fontBoundingBoxAscent - m.actualBoundingBoxAscent, tail = m.fontBoundingBoxDescent - ctx.measureText('gp').actualBoundingBoxDescent;
    let cap = 0;
    for (const e of [root, ...root.querySelectorAll('*')]) {
      if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) continue;
      const c = getComputedStyle(e); ctx.font = `${c.fontStyle} ${c.fontWeight} ${c.fontSize} ${c.fontFamily}`;
      cap = Math.max(cap, ctx.measureText('H').actualBoundingBoxAscent);
    }
    for (const r of rects) { const mid = (r.top + r.bottom) / 2, l = lines.find(l => Math.abs(l.mid - mid) < r.height * .4);
      if (l) { l.x0 = Math.min(l.x0, r.left); l.x1 = Math.max(l.x1, r.right) } else lines.push({mid, x0: r.left, x1: r.right}) }
    root.setAttribute('data-shots-id', ++id);
    const strokes = parts.filter(c => parseFloat(c.webkitTextStrokeWidth) > .03 * parseFloat(c.fontSize))
      .map(c => c.webkitTextStrokeColor.match(/[\\d.]+/g).map(Number)).filter(c => c.length === 3 || c[3] > .9);
    texts.push({id, words, strokes, text: root.innerText ? root.innerText.trim() : root.textContent.trim(), headline: root.hasAttribute('data-headline'), cap,
      clipped: parts.some(c => c.webkitBackgroundClip.includes('text')), top: rects[0].top + inset, ink: Math.max(...rects.map(r => r.bottom)) - tail, lines: lines.map(l => l.x1 - l.x0),
      ui: !!root.closest('[data-ui]'), bleed: !!root.closest('[data-bleed]'),
      copy: !!root.closest('[data-copy],[data-headline]'),
      x0: Math.min(...rects.map(r => r.left)) - ox, x1: Math.max(...rects.map(r => r.right)) - ox,
      y0: Math.min(...rects.map(r => r.top)), y1: Math.max(...rects.map(r => r.bottom))});
  }
  const images = [...strip.querySelectorAll('img')].map(i => { const c = getComputedStyle(i);
    return {src: i.getAttribute('src'), nw: i.naturalWidth, nh: i.naturalHeight, w: i.offsetWidth, h: i.offsetHeight, soft: i.hasAttribute('data-soft'), fit: c.objectFit, svg: /\\.svg|image\\/svg/.test(i.src)} });
  const keys = [...strip.querySelectorAll('[data-key]')].map(e => { const r = e.getBoundingClientRect();
    return {name: e.getAttribute('data-key') || e.tagName, x0: r.left - ox, x1: r.right - ox, y0: r.top, y1: r.bottom} });
  const panels = [...strip.querySelectorAll('.panel')].map(p => ({i: Math.round((p.getBoundingClientRect().left - ox) / W),
    pattern: p.dataset.pattern || '', alt: p.dataset.alt || ''}));
  const across = [...strip.querySelectorAll('.across')].filter(shown).map(e => { const r = e.getBoundingClientRect();
    return {name: e.getAttribute('src') || e.className, x0: r.left - ox, x1: r.right - ox} });
  const ui = [...strip.querySelectorAll('[data-ui]')].filter(shown).map(e => { const r = e.getBoundingClientRect();
    return {x0: r.left - ox, x1: r.right - ox, y0: r.top, y1: r.bottom} });
  const fonts = [...document.fonts].filter(f => f.status !== 'loaded').map(f => f.family + ' ' + f.weight);
  return {texts, images, keys, panels, ui, across, fonts};
})()"""


def windows(n):
    """(first panel captured, first kept, last kept + 1) so that no kept panel touches a capture edge except the set's own."""
    if n <= WINDOW:
        return [(0, 0, n)]
    return [(0, 0, n // 2), (n - WINDOW, n // 2, n)]


def settled(a, b):
    """True when two captures match but for a few edge pixels. A tile still painting differs over 65,000 or more."""
    diff = ImageChops.difference(a, b).convert("L").histogram()
    return sum(diff[16:]) < 2000


def capture(chrome, w, h, scale, n):
    out = Image.new("RGB", (w * n * scale, h * scale))
    for start, a, b in windows(n):
        chrome.js(f"document.querySelector('.strip').style.left = '{-start * w}px'; new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        last = chrome.shot()
        for _ in range(4):
            again = chrome.shot()
            if settled(last, again):
                break
            last = again
        else:
            x0, y0, x1, y1 = ImageChops.difference(last, again).getbbox()
            sys.exit(f"The page does not hold still between captures: css px {x0 // scale + start * w},{y0 // scale} to {x1 // scale + start * w},{y1 // scale}. Remove video, canvas loops or random values there.")
        out.paste(last.crop(((a - start) * w * scale, 0, (b - start) * w * scale, h * scale)), (a * w * scale, 0))
    chrome.js("document.querySelector('.strip').style.left = '0px'")
    return out


def page_target(path):
    html = path.read_text(encoding="utf-8")
    t = re.search(r'data-target="([\w-]+)"', html)
    n = re.search(r'data-panels="(\d+)"', html)
    if not t or t.group(1) not in TARGETS:
        sys.exit(f'{path}: <body data-target="..."> must be one of: {", ".join(TARGETS)}')
    return t.group(1), int(n.group(1)) if n else 1


# ---------- checks ----------

def lum(rgb):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def letters(shots, box, strokes=()):
    """(share of letter pixels that do not show, share of the visible ones under 2.5:1, typical contrast).
    shots: the page, the page without its letters, the letters alone in black on white.
    Contrast is against what is behind the letter or against its own outline, whichever is stronger."""
    parts = [s.crop(box) for s in shots]
    if parts[0].width > 700:
        size = (700, max(1, round(parts[0].height * 700 / parts[0].width)))
        parts = [p.resize(size, Image.NEAREST) for p in parts]
    a, b, mask = (p.tobytes() for p in parts)
    edges = [lum(c) for c in strokes]
    total, ratios = 0, []
    for i in range(0, len(a), 3):
        if mask[i] > 60:
            continue
        total += 1
        p, q = a[i:i + 3], b[i:i + 3]
        if abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) > 24:
            x = lum(p)
            ratios.append(max((max(x, y) + 0.05) / (min(x, y) + 0.05) for y in [lum(q), *edges]))
    if not ratios:
        return (1.0 if total else 0.0), 0.0, 0.0
    ratios.sort()
    return 1 - len(ratios) / total, sum(r < 2.5 for r in ratios) / len(ratios), ratios[len(ratios) // 2]


def sliver(strip, seam, way, over):
    """True when the first pixels past a seam hold art: unlike their own ground and unlike what follows the art.
    A transparent margin, or other art further in, does not count."""
    def col(d):
        x = round(seam + way * d) - (way < 0)
        raw = strip.crop((x, 0, x + 1, strip.height)).tobytes()
        return [raw[i:i + 3] for i in range(0, len(raw), 3)]
    near, beyond = col(1), col(over + 6)
    ground = sorted(near, key=sum)[len(near) // 2]
    far = lambda p, q: sum(abs(m - n) for m, n in zip(p, q)) > 60
    return sum(far(p, ground) and far(p, q) for p, q in zip(near, beyond)) > 12


def audit(name, n, data, strip, bare, solo, fallback, failed, remote):
    store, w, h, scale, limit, safe, _ = TARGETS[name]
    out = []
    add = lambda level, where, msg: out.append((level, where, msg))
    where = lambda t: "asset" if name in CREATIVE else f"panel {int(max(0, min(n - 1, (t['x0'] + t['x1']) / 2 // w))) + 1}"
    short = lambda s: '"' + (" ".join(s.split())[:40]) + '"'

    if n > limit:
        add("FAIL", "set", f"{n} panels, the slot takes {limit}")
    if name in ("iphone", "ipad") and 3 < n < FULL_SET:
        add("WARN", "set", f"{n} panels, a full set has {FULL_SET} or more")
    for url in failed:
        add("FAIL", "set", f"file did not load: {url}")
    for url in remote:
        add("WARN", "set", f"loaded from the network, save it locally: {url}")
    for f in data["fonts"]:
        add("FAIL", "set", f"font did not load: {f}")
    for i in data["images"]:
        if not i["nw"] or not i["w"] or i["svg"]:
            continue
        if i["fit"] == "fill" and i["h"] and abs(i["w"] / i["h"] / (i["nw"] / i["nh"]) - 1) > 0.015:
            add("FAIL", "set", f"stretched image: {i['src']}")
        need = (max if i["fit"] == "cover" else min)(i["w"] * scale / i["nw"], i["h"] * scale / i["nh"])
        if need > 1.25 and not i["soft"]:
            add("WARN", "set", f"image enlarged {need:.1f}x past its pixels: {i['src']} (data-soft if it is blurred on purpose)")

    for t in data["texts"]:
        at = where(t)
        for level, pattern, why in LINT[store]:
            if re.search(pattern, t["text"], re.I):
                add(level, at, f"{short(t['text'])} reads as {why}")
        if re.search("[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]", re.sub("[★☆✓✔✕✖]", "", t["text"])):
            add("WARN", at, f"{short(t['text'])} has an emoji: Apple's own emoji art may not ship, use an openly licensed picture")
        if t["ui"] or t["bleed"]:
            continue
        first, last = t["x0"] // w, (t["x1"] - 0.5) // w
        if name not in CREATIVE and first != last:
            add("FAIL", at, f"{short(t['text'])} is cut by a panel edge")
        elif t["x0"] < -1 or t["x1"] > w * n + 1 or t["y0"] < -1 or t["y1"] > h + 1:
            add("FAIL", at, f"{short(t['text'])} runs off the canvas")
        elif name not in CREATIVE and min(t["x0"] - first * w, (first + 1) * w - t["x1"]) < 0.05 * w:
            add("WARN", at, f"{short(t['text'])} sits closer than 5% to the side edge")
        if safe and not inside({**t, 'y0': t['top'], 'y1': t['ink']}, safe, scale):  # the letters, not the line box
            add("FAIL", at, f"{short(t['text'])} leaves the safe area")
        if t["id"] in fallback:
            add("FAIL", at, f"{short(t['text'])} mixes fonts, the chosen one lacks some letters: {fallback[t['id']]}")
        crop = lambda r: tuple(int(v * scale) for v in (max(0, r["x0"]), max(0, r["y0"]), min(w * n, r["x1"]), min(h, r["y1"])))
        real = lambda b: b[2] > b[0] and b[3] > b[1]
        if t["copy"] and not t["clipped"] and real(crop(t)):
            shots = (strip, bare, solo)
            for word in t["words"]:
                hidden = letters(shots, crop(word))[0] if real(crop(word)) else 0
                if hidden > 0.15:
                    add("FAIL" if hidden > 0.45 else "WARN", at, f"{short(word['text'])}: {hidden:.0%} of the letters do not show, covered by art or the same colour as the ground")
            _, weak, typical = letters(shots, crop(t), t["strokes"])
            if weak > 0.2:
                add("WARN", at, f"{short(t['text'])} is hard to read: {weak:.0%} of the letters sit under 2.5:1 on what is behind them (typical {typical:.1f}:1)")
        ratio = t["cap"] / h
        if t["headline"]:
            words = len(t["text"].split())
            if name not in CREATIVE and ratio < 0.028:
                add("WARN", at, f"headline letters are {ratio:.1%} of the height, weak at thumbnail size (feature 3 to 4%, first panel 5 to 8%)")
            if name in ("search", "feature") and ratio < 0.0795:
                add("WARN", at, f"letters are {ratio:.1%} of the height, a small tile needs 8% or more")
            if words > 7:
                add("WARN", at, f"headline has {words} words: {short(t['text'])}")
            if len(t["lines"]) > 1 and t["lines"][-1] < 0.25 * max(t["lines"]):
                add("WARN", at, f"headline ends on a stub line: {short(t['text'])}")
            if store == "play" and (t["x1"] - t["x0"]) * (t["y1"] - t["y0"]) > 0.2 * w * h:
                add("WARN", at, "tagline covers more than 20% of the image")
        elif t["copy"] and ratio < 0.011:
            add("WARN", at, f"{short(t['text'])} is too small to read in the gallery")

    for k in data["keys"]:
        if safe and not inside(k, safe, scale):
            add("FAIL", "asset", f"key art '{k['name']}' leaves the safe area")

    if name not in CREATIVE:
        panels = sorted(data["panels"], key=lambda p: p["i"])
        if len(panels) != n:
            add("FAIL", "set", f"data-panels says {n}, the page has {len(panels)} .panel sections")
        heads = {int((t["x0"] + t["x1"]) / 2 // w) for t in data["texts"] if t["headline"]}
        for p in panels:
            if p["i"] not in heads:
                add("WARN", f"panel {p['i'] + 1}", "no data-headline")
            if store == "play" and not 0 < len(p["alt"]) <= 140:
                add("WARN", f"panel {p['i'] + 1}", f"data-alt has {len(p['alt'])} characters, Google Play wants 1 to 140")
        used = sum(any(min(u["x1"], (i + 1) * w) - max(u["x0"], i * w) > 0.3 * w and min(u["y1"], h) - max(u["y0"], 0) > 0.12 * h for u in data["ui"]) for i in range(n))
        if used * 2 <= n:
            add("NOTE" if n <= 3 else "FAIL" if store == "apple" else "WARN", "set", f"{used} of {n} panels show real app UI (data-ui); Apple wants more than half of the finished set" + (", a draft of the first panels may have fewer" if n <= 3 else ""))
        for e in data["across"]:
            for x, over, way in ((e["x0"], -e["x0"] % w, -1), (e["x1"], e["x1"] % w, 1)):
                if 0.5 < over < 0.02 * w and 0 < x < n * w and sliver(strip, (x - way * over) * scale, way, over * scale):
                    add("WARN", "set", f"{e['name']} crosses a seam by only {over:.0f} px, a sliver in the next panel")
        for a, b, c in zip(panels, panels[1:], panels[2:]):
            if a["pattern"] and a["pattern"] == b["pattern"] == c["pattern"]:
                add("WARN", f"panel {c['i'] + 1}", f"third '{c['pattern']}' in a row")
    return out


def inside(t, safe, scale):
    x, y, w, h = (v / scale for v in safe)
    return t["x0"] >= x - 1 and t["y0"] >= y - 1 and t["x1"] <= x + w + 1 and t["y1"] <= y + h + 1


# ---------- review pictures ----------

def font(size):
    wide = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
    if pathlib.Path(wide).exists():
        return ImageFont.truetype(wide, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def rounded(img, radius):
    m = Image.new("L", (img.width * 2, img.height * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), radius * 2, fill=255)
    out = img.convert("RGB")
    out.putalpha(m.resize(img.size, Image.LANCZOS))
    return out


def row(panels, width, bg):
    """Panels as the store shows them: rounded, with its gap."""
    gap = max(4, round(width * GAP))
    h = round(panels[0].height * width / panels[0].width)
    out = Image.new("RGB", (len(panels) * (width + gap) - gap, h), bg)
    for i, p in enumerate(panels):
        t = rounded(p.resize((width, h), Image.LANCZOS), round(width * 0.07))
        out.paste(t, (i * (width + gap), 0), t)
    return out


def stack(rows, path, bg="#f2f2f5", ink="#55555c"):
    pad, label = 36, 34
    out = Image.new("RGB", (max(r.width for _, r in rows) + 2 * pad, sum(r.height + label + pad for _, r in rows) + pad), bg)
    d, y = ImageDraw.Draw(out), pad
    for text, r in rows:
        d.text((pad, y), text, fill=ink, font=font(18))
        out.paste(r, (pad, y + label))
        y += r.height + label + pad
    out.save(path)


def review_panels(panels, mute, path):
    width = min(330, 2200 // len(panels))
    stack([("Gallery", row(panels, width, "#f2f2f5")),
           ("Search size, first three - does one phrase and one shape survive?   |   dark mode",
            side(row(panels[:3], 118, "#ffffff"), row(panels[:3], 118, "#000000"))),
           ("Mute test, all copy hidden - is it still clear what the app does?", row(mute, min(220, width), "#f2f2f5"))], path)


def side(a, b):
    out = Image.new("RGB", (a.width + b.width + 80, max(a.height, b.height) + 32), "#f2f2f5")
    for img, x, bg in ((a, 0, "#ffffff"), (b, a.width + 48, "#000000")):
        out.paste(Image.new("RGB", (img.width + 32, img.height + 32), bg), (x, 0))
        out.paste(img, (x + 16, 16))
    return out


def crop_to(img, ratio, cx=0.5, cy=0.5):
    w, h = img.size
    cw, ch = (round(h * ratio), h) if w / h > ratio else (w, round(w / ratio))
    x, y = round(max(0, min(w - cw, w * cx - cw / 2))), round(max(0, min(h - ch, h * cy - ch / 2)))
    return img.crop((x, y, x + cw, y + ch))


def review_creative(name, img, path):
    big = img.copy()
    k = 1400 / big.width
    big = big.resize((1400, round(big.height * k)), Image.LANCZOS)
    x, y, w, h = (v * k for v in TARGETS[name][5])
    ImageDraw.Draw(big).rectangle((x, y, x + w, y + h), outline="#ff2d55", width=3)
    fit = lambda i, width: i.resize((width, round(i.height * width / i.width)), Image.LANCZOS)
    rows = [("Safe area in red: words, faces and the subject stay inside", big)]
    cx, cy = (x + w / 2) / big.width, (y + h / 2) / big.height
    if name in ("header", "universal"):
        phone = fit(crop_to(img, 1.5, cx, cy), 402)
        d = ImageDraw.Draw(phone, "RGBA")
        d.rounded_rectangle((138, 10, 264, 44), 17, fill=(0, 0, 0, 255))
        for bx in (16, 346):
            d.ellipse((bx, 56, bx + 40, 96), fill=(255, 255, 255, 150))
        rows.append(("Header on iPhone, about 1.5:1, under the status bar and buttons (approximate)", phone))
        rows.append(("Header on iPhone Duo open, about 2.7:1 (approximate)", fit(crop_to(img, 2.7, cx, cy), 669)))
    if name in ("search", "universal"):
        rows.append(("Search tile on iPhone", rounded_on(fit(crop_to(img, 1.5, cx, cy), 370), 20)))
    if name == "feature":
        tile = fit(crop_to(img, 16 / 9), 363)
        c = tile.copy()
        d = ImageDraw.Draw(c, "RGBA")
        d.ellipse((153, 74, 209, 130), fill=(0, 0, 0, 170))
        d.polygon([(174, 90), (174, 114), (194, 102)], fill="white")
        both = Image.new("RGB", (363 * 2 + 40, tile.height), "#f2f2f5")
        both.paste(rounded_on(tile, 8), (0, 0))
        both.paste(rounded_on(c, 8), (403, 0))
        rows.append(("Google Play card at 16:9, without and with a preview video", both))
    stack(rows, path)


def rounded_on(img, radius, bg="#f2f2f5"):
    out = Image.new("RGB", img.size, bg)
    r = rounded(img, radius)
    out.paste(r, (0, 0), r)
    return out


# ---------- commands ----------

def cmd_targets(_):
    for name, (store, w, h, s, n, safe, note) in TARGETS.items():
        print(f"{name:17} {store:6} canvas {w}x{h} css px, up to {n:2}  {note}" + (f"; safe area css {'x'.join(str(round(v / s)) for v in safe[2:])} at {round(safe[0] / s)},{round(safe[1] / s)}" if safe else ""))


def cmd_new(a):
    store, w, h, _, limit, safe, _ = TARGETS[a.target]
    n = 1 if a.target in CREATIVE else a.panels
    if n > limit:
        sys.exit(f"{a.target} takes at most {limit} panels")
    out = pathlib.Path(a.out)
    if out.suffix != ".html" or out.exists():
        sys.exit(f"{out} exists already" if out.suffix == ".html" else "Give the page to write, such as set/header.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    for css in ("base.css", "kit.css"):
        if not (out.parent / css).exists():
            shutil.copy(HERE.parent / "assets" / css, out.parent / css)
    alt = ' data-alt=""' if store == "play" and a.target not in CREATIVE else ""
    head = f"left: {round(w * .05)}px; width: {round(w * .9)}px; top: {round(h * .055)}px; font-size: {round(h * .05)}px"
    first = '\n    <h2 data-headline>Quiet words <b>loud words</b></h2>'
    if a.target in CREATIVE:
        x, y, sw, _ = (round(v / TARGETS[a.target][3]) for v in safe)
        head = f"left: {x + 4}px; width: {sw - 8}px; top: {y}px; font-size: {round(min(h * .118, sw / 6.5))}px"
    elif a.target == "iphone":  # a starting point with the kit's phone; replace the ground, the type and the screen
        first += '\n    <div class="bloom" style="--c:#fff;left:-60px;top:160px;width:560px;height:560px"></div>\n    <div class="phone" data-ui style="--d:388px;left:26px;top:192px;z-index:3"><div class="screen full"><div class="island"></div></div></div>'
    panels = "\n".join(f'  <section class="panel" style="--i:{i}" data-pattern=""{alt}>{first if i == 0 else ""}\n  </section>' for i in range(n))
    out.write_text(f"""<!doctype html>
<html lang="{a.lang}">
<head>
<meta charset="utf-8">
<title>{out.stem}</title>
<link rel="stylesheet" href="base.css">
<link rel="stylesheet" href="kit.css">
<style>
/* paste the @font-face rules here */
:root {{ --ink: #111; --loud: #111 }}
.strip {{ font-family: system-ui, sans-serif; color: var(--ink); background: linear-gradient(#fff, #e6e6ec) }}
h2 {{ position: absolute; z-index: 6; {head}; line-height: 1; letter-spacing: -.02em; text-align: center; white-space: nowrap }}
h2 b {{ display: block; font-weight: 900; color: var(--loud) }}
</style>
</head>
<body data-target="{a.target}" data-panels="{n}">
<div class="strip" style="--w:{w}px;--h:{h}px;--n:{n}">
{panels}
</div>
</body>
</html>
""", encoding="utf-8")
    print(out)


def get(url, tries=2):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (screenshot-research)"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tries - 1 or getattr(e, "code", 0) == 404:
                raise


def cmd_font(a):
    """Download an OFL family from github.com/google/fonts and print its @font-face rules."""
    slug = re.sub(r"[^a-z0-9]", "", a.family.lower())
    base = f"https://raw.githubusercontent.com/google/fonts/main/ofl/{slug}/"
    try:
        meta = get(base + "METADATA.pb").decode()
    except urllib.error.HTTPError:
        sys.exit(f"{a.family} is not in google/fonts under the OFL licence.")
    family = re.search(r'^name: "(.+)"', meta, re.M).group(1)
    axes = {t: (lo, hi) for t, lo, hi in re.findall(r'axes \{\s*tag: "(\w+)"\s*min_value: ([\d.-]+)\s*max_value: ([\d.-]+)', meta)}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}-OFL.txt").write_bytes(get(base + "OFL.txt"))
    num = lambda v: f"{float(v):g}"
    for block in re.findall(r"fonts \{(.*?)\n\}", meta, re.S):
        field = lambda k: re.search(rf'{k}: "?([^"\n]+)"?', block).group(1)
        file, style, weight = field("filename"), field("style"), field("weight")
        name = re.sub(r"[\[\],]", "-", file).replace("-.", ".")
        (out / name).write_bytes(get(base + urllib.parse.quote(file)))
        if "wght" in axes:
            weight = " ".join(map(num, axes["wght"]))
        stretch = f" font-stretch: {num(axes['wdth'][0])}% {num(axes['wdth'][1])}%;" if "wdth" in axes else ""
        print(f'@font-face {{ font-family: "{family}"; src: url("{out.name}/{name}"); font-weight: {weight}; font-style: {style};{stretch} }}')
    extra = sorted(set(axes) - {"wght", "wdth"})
    print(f"/* languages: {', '.join(re.findall(r'^subsets: .(.+).$', meta, re.M))}" + (f"; more axes: {', '.join(extra)}" if extra else "") + " */")


def cmd_shelf(a):
    q = urllib.parse.urlencode({"term": a.term, "entity": "software", "country": a.country, "limit": 40})
    apps = [r for r in json.loads(get("https://itunes.apple.com/search?" + q))["results"] if len(r.get("screenshotUrls") or []) >= 1][:a.limit]
    if not apps:
        sys.exit("No App Store results with screenshots for that term.")
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    urls = [(i, u) for i, r in enumerate(apps) for u in r["screenshotUrls"][:3]]

    def load(item):
        try:
            return item[0], Image.open(io.BytesIO(get(item[1]))).convert("RGB")
        except Exception:
            return item[0], None
    with ThreadPoolExecutor(8) as pool:
        shots = list(pool.map(load, urls))
    cells = [(r["trackName"], [s for i, s in shots if i == k and s]) for k, r in enumerate(apps)]
    for d in a.mine or []:
        files = sorted(pathlib.Path(d).glob("[0-9][0-9].png"))[:3]
        if not files:
            sys.exit(f"{d}: no 01.png, 02.png, 03.png. Render the set first.")
        label = "/".join([p for p in pathlib.Path(d).resolve().parts if p not in ("out", "final")][-2:])
        cells.insert(min(len(cells), 2 + 3 * (a.mine.index(d))), (f"> yours: {label}", [Image.open(f).convert("RGB") for f in files]))
    cw, ch, cols = 420, 330, 3
    sheet = Image.new("RGB", (cols * cw + 30, -(-len(cells) // cols) * ch + 30), "#ffffff")
    d = ImageDraw.Draw(sheet)
    for k, (name, imgs) in enumerate(cells):
        x, y = 30 + k % cols * cw, 24 + k // cols * ch
        d.text((x, y), name[:44], fill="#111114", font=font(15))
        for img in imgs:
            if img.width > img.height:  # a landscape shot fills the row alone
                t = img.resize((380, round(img.height * 380 / img.width)), Image.LANCZOS)
                sheet.paste(t, (x, y + 28), None)
                break
            t = img.resize((118, round(img.height * 118 / img.width)), Image.LANCZOS)
            sheet.paste(rounded_on(t, 9, "#ffffff"), (x, y + 28))
            x += 126
    sheet.save(out)
    print(out)
    for r in apps:
        print(f"  {r['trackName']}  rating {r.get('averageUserRating', 0):.1f} ({r.get('userRatingCount', 0)})  {len(r['screenshotUrls'])} shots  {r['trackViewUrl'].split('?')[0]}")


def cmd_board(a):
    """Whole live sets at a size where craft shows, one picture per app, plus one sheet with ours on top."""
    ids = [m.group() if (m := re.search(r"\d{6,}", x)) else sys.exit(f"{x}: give an App Store id or link") for x in a.app]
    found = {str(r["trackId"]): r for r in json.loads(get("https://itunes.apple.com/lookup?" + urllib.parse.urlencode({"id": ",".join(ids), "country": a.country})))["results"]} if ids else {}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    big = lambda u: re.sub(r"/\d+x\d+bb\.", "/660x1434bb.", u)
    rows = []
    for d in a.mine or []:
        files = sorted(pathlib.Path(d).glob("[0-9][0-9].png"))
        if not files:
            sys.exit(f"{d}: no 01.png, 02.png. Render the set first.")
        rows.append((f"> ours: {d}", "ours" if len(a.mine) == 1 else f"ours-{len(rows) + 1}", [Image.open(f).convert("RGB") for f in files]))
    with ThreadPoolExecutor(8) as pool:
        for i in ids:
            shots = found.get(i, {}).get("screenshotUrls")
            if not shots:
                print(f"  {i}: no iPhone screenshots in the {a.country} store")
                continue
            imgs = list(pool.map(lambda u: Image.open(io.BytesIO(get(big(u)))).convert("RGB"), shots))
            name = found[i]["trackName"]
            rows.append((name, (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or i)[:32], imgs))
    if not rows:
        sys.exit("Nothing to show.")
    for name, slug, imgs in rows:
        stack([(name, row(imgs, 330, "#f2f2f5"))], out / f"{slug}.png")
        print(out / f"{slug}.png", f"({len(imgs)} panels)")
    stack([(name, row(imgs[:8], 220, "#f2f2f5")) for name, _, imgs in rows], out / "board.png")
    print(out / "board.png")


def clean_cutout(photo, cut):
    """Fill pinholes (a logo the mask took for background), pull the edge in past the old background's fringe, trim."""
    alpha = cut.getchannel("A")
    solid = alpha.point(lambda v: 255 if v > 127 else 0)
    k = min(1, 1000 / max(solid.size))
    small = Image.new("L", (round(solid.width * k) + 2, round(solid.height * k) + 2), 0)
    small.paste(solid.resize((small.width - 2, small.height - 2), Image.NEAREST), (1, 1))
    outside = small.copy()
    ImageDraw.floodfill(outside, (0, 0), 255)
    holes = outside.point(lambda v: 255 - v)
    filled = 0
    while box := holes.getbbox():
        x = next(x for x in range(box[0], box[2]) if holes.getpixel((x, box[1])))
        one = holes.copy()
        ImageDraw.floodfill(one, (x, box[1]), 128)
        one = one.point(lambda v: 255 if v == 128 else 0)
        # a gap between arm and body is large and real; only small ones are mistakes
        if one.histogram()[255] < 0.004 * small.histogram()[255]:
            big = one.crop((1, 1, one.width - 1, one.height - 1)).filter(ImageFilter.MaxFilter(5)).resize(alpha.size, Image.BILINEAR)
            alpha = ImageChops.lighter(alpha, big)
            filled += 1
        holes = ImageChops.subtract(holes, one)
    # Vision's mask is coarse, so the edge comes out in steps: blur them away, then cut a little inside the old line
    soft = max(1.5, max(alpha.size) / 450)
    alpha = alpha.filter(ImageFilter.GaussianBlur(soft)).point(lambda v: max(0, min(255, round((v - 150) * 3.4))))
    out = photo.convert("RGB").resize(cut.size) if photo.size != cut.size else photo.convert("RGB")
    out.putalpha(alpha)
    return out.crop(alpha.point(lambda v: 255 if v > 8 else 0).getbbox()), filled


def cmd_cut(a):
    if sys.platform != "darwin" or not shutil.which("swift"):
        sys.exit("cut needs macOS 14 and Xcode's command line tools. Elsewhere use any background remover, then check the edge.")
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "raw.png"
        r = subprocess.run(["swift", str(HERE / "cut.swift"), a.photo, str(raw)], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"{a.photo}: {r.stderr.strip()[-300:]}")
        done, filled = clean_cutout(ImageOps.exif_transpose(Image.open(a.photo)), Image.open(raw))
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done.save(out)
    print(f"{out}  {done.width}x{done.height}, {filled} small hole(s) filled. Look at the edge at 200% on the panel's own ground.")


def cmd_asset(a):
    """One element of a page as a transparent PNG: a rebuilt card, a call-out, a prop to reuse on several pages."""
    page = pathlib.Path(a.page).resolve()
    if not page.exists():
        sys.exit(f"{page}: no such page")
    with Chrome() as chrome:
        chrome.call("Emulation.setDeviceMetricsOverride", width=a.view, height=a.view, deviceScaleFactor=a.scale, mobile=False)
        chrome.call("Page.navigate", url=page.as_uri())
        chrome.wait("Page.loadEventFired")
        box = chrome.js("""(async () => { await Promise.all([...document.fonts].map(f => f.load().catch(() => 0))); await Promise.all([...document.images].map(i => i.decode().catch(() => 0)));
          document.documentElement.style.background = document.body.style.background = 'transparent';
          const e = document.querySelector(%s); if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height} })()""" % json.dumps(a.select))
        if not box:
            sys.exit(f"{a.select}: nothing matches on the page")
        clip = {"x": box["x"] - a.pad, "y": box["y"] - a.pad, "width": box["width"] + 2 * a.pad, "height": box["height"] + 2 * a.pad, "scale": 1}
        chrome.call("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
        img = Image.open(io.BytesIO(base64.b64decode(chrome.call("Page.captureScreenshot", format="png", clip=clip, captureBeyondViewport=True)["data"]))).convert("RGBA")
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"{out}  {img.width}x{img.height}")


def cmd_render(a):
    bad = 0
    with Chrome() as chrome:
        for page in map(pathlib.Path, a.pages):
            bad += render(chrome, page.resolve(), pathlib.Path(a.out), a.also or [])
    sys.exit(1 if bad else 0)


def render(chrome, page, root, also):
    name, n = page_target(page)
    store, w, h, scale, _, _, _ = TARGETS[name]
    view = min(n, WINDOW)
    chrome.events.clear()
    chrome.call("Emulation.setDeviceMetricsOverride", width=w * view, height=h, deviceScaleFactor=scale, mobile=False)
    chrome.call("Page.navigate", url=page.as_uri())
    chrome.wait("Page.loadEventFired")
    fill = {"w": w, "h": h, "n": n}
    chrome.js(PREP % fill)
    data = chrome.js(AUDIT.replace("%(w)d", str(w)))
    urls = {e["params"]["requestId"]: e["params"]["request"]["url"] for e in chrome.events if e.get("method") == "Network.requestWillBeSent"}
    failed = {urls.get(e["params"]["requestId"], "?") for e in chrome.events if e.get("method") == "Network.loadingFailed"}
    remote = {u for u in urls.values() if u.startswith("http")}

    fallback = {}
    doc = chrome.call("DOM.getDocument", depth=0)["root"]["nodeId"]
    for t in data["texts"]:
        if not t["copy"]:
            continue
        node = chrome.call("DOM.querySelector", nodeId=doc, selector=f'[data-shots-id="{t["id"]}"]')["nodeId"]
        used = chrome.call("CSS.getPlatformFontsForNode", nodeId=node)["fonts"]
        if any(f["isCustomFont"] for f in used) and not all(f["isCustomFont"] for f in used):
            fallback[t["id"]] = ", ".join(f["familyName"] for f in used if not f["isCustomFont"])

    strip = capture(chrome, w, h, scale, n)
    chrome.js("document.documentElement.className = 'bare'")
    bare = capture(chrome, w, h, scale, n)
    chrome.js("document.documentElement.className = 'solo'")
    solo = capture(chrome, w, h, scale, n)
    if name not in CREATIVE:
        chrome.js("document.documentElement.className = 'mute'")
        mute = capture(chrome, w, h, scale, n)
    out = root / page.stem
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("[0-9][0-9].png"):
        old.unlink()
    cut = lambda img: [img.crop((i * w * scale, 0, (i + 1) * w * scale, h * scale)) for i in range(n)]
    panels = cut(strip)
    issues = audit(name, n, data, strip, bare, solo, fallback, failed, remote)
    if name in CREATIVE:
        file = out / f"{name}.png"
        panels[0].save(file, optimize=True)
        review_creative(name, panels[0], out / "review.png")
        files = [file]
    else:
        files = []
        for i, p in enumerate(panels):
            files.append(out / f"{i + 1:02}.png")
            p.save(files[-1])
        for size in also:
            aw, ah = map(int, size.split("x"))
            if abs((aw / ah) / (w / h) - 1) > 0.006:
                sys.exit(f"{size} has another shape than {name}: lay it out as its own page instead of resizing.")
            (out / size).mkdir(exist_ok=True)
            for old in (out / size).glob("[0-9][0-9].png"):
                old.unlink()
            for i, p in enumerate(panels):
                p.resize((aw, ah), Image.LANCZOS).save(out / size / f"{i + 1:02}.png")
        review_panels(panels, cut(mute), out / "review.png")
        alts = [p["alt"] for p in sorted(data["panels"], key=lambda p: p["i"])]
        if any(alts):
            (out / "alt.txt").write_text("\n".join(f"{i + 1:02} {t}" for i, t in enumerate(alts)) + "\n", encoding="utf-8")
    if store == "play":
        for f in files:
            if f.stat().st_size > 8_000_000:
                issues.append(("FAIL", f.name, "over Google Play's 8 MB"))

    fails = sum(i[0] == "FAIL" for i in issues)
    print(f"{page.name}: {n} x {w * scale}x{h * scale} -> {out}")
    for t in (t for t in data["texts"] if t["headline"]):
        print(f"  headline {' '.join(t['text'].split())!r}: letters {t['cap'] / h:.1%} of height, {len(t['lines'])} line(s), letters start at {t['top'] / h:.1%}")
    for level, where, msg in dict.fromkeys(issues):
        print(f"  {level}  {where}: {msg}")
    print(f"  {fails} FAIL, {sum(i[0] == 'WARN' for i in set(issues))} WARN. Now open {out / 'review.png'}")
    return fails


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("targets", help="list canvases, limits and safe areas").set_defaults(f=cmd_targets)
    c = s.add_parser("new", help="write an empty page for one target")
    c.add_argument("out"); c.add_argument("--target", default="iphone", choices=TARGETS); c.add_argument("--panels", type=int, default=8)
    c.add_argument("--lang", default="en"); c.set_defaults(f=cmd_new)
    c = s.add_parser("font", help="download a free font family and print its CSS")
    c.add_argument("family"); c.add_argument("-o", "--out", default="fonts"); c.set_defaults(f=cmd_font)
    c = s.add_parser("shelf", help="first three screenshots of live App Store results, at search size")
    c.add_argument("--term", required=True); c.add_argument("--country", default="us"); c.add_argument("--limit", type=int, default=12)
    c.add_argument("--mine", action="append", metavar="DIR", help="a rendered set to place among them"); c.add_argument("-o", "--out", default="shelf.png")
    c.set_defaults(f=cmd_shelf)
    c = s.add_parser("board", help="whole live sets, large, to judge craft; with --mine, ours on top of them")
    c.add_argument("--app", action="append", default=[], metavar="ID", help="App Store id or link"); c.add_argument("--country", default="us")
    c.add_argument("--mine", action="append", metavar="DIR", help="a rendered set"); c.add_argument("-o", "--out", default="board"); c.set_defaults(f=cmd_board)
    c = s.add_parser("cut", help="lift the subject out of a photo to a trimmed transparent PNG (macOS)")
    c.add_argument("photo"); c.add_argument("-o", "--out", required=True); c.set_defaults(f=cmd_cut)
    c = s.add_parser("asset", help="one element of a page as a transparent PNG, such as a rebuilt card")
    c.add_argument("page"); c.add_argument("--select", default=".asset", metavar="CSS"); c.add_argument("-o", "--out", required=True)
    c.add_argument("--scale", type=float, default=4); c.add_argument("--pad", type=int, default=0, help="css px around it, for its shadow")
    c.add_argument("--view", type=int, default=1200); c.set_defaults(f=cmd_asset)
    c = s.add_parser("render", help="render pages to store PNGs, check them and make review.png")
    c.add_argument("pages", nargs="+"); c.add_argument("-o", "--out", default="out")
    c.add_argument("--also", action="append", metavar="WxH", help="extra size of the same shape, such as 1206x2622"); c.set_defaults(f=cmd_render)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
