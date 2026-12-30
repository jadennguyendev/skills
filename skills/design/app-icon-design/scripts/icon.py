#!/usr/bin/env python3
"""App icon toolkit: check, sheet, shelf, export. Needs Pillow and resvg (or rsvg-convert).

Source SVG contract (see references/construction.md):
  viewBox="0 0 1024 1024"; <rect id="bg"> with a solid fill or a linearGradient;
  every visible foreground shape inside a top-level <g id="layer-NAME">, back to front;
  baked lighting (rim, shadow, glow, grain) carries class="fx";
  a feature painted on the body, not cut through it, carries class="cut".
"""
import argparse, copy, io, json, math, pathlib, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat
except ImportError:
    sys.exit("Pillow is missing. Run: uv run --with pillow python <this script> ...")

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
RENDITIONS = ["Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"]
SIZES = [180, 120, 80, 58, 40]


def tag(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def load(path):
    root = ET.parse(path).getroot()
    bg = next((e for e in root if e.get("id") == "bg"), None)
    layers = [e for e in root if (e.get("id") or "").startswith("layer-")]
    if bg is None or not layers:
        sys.exit(f'{path}: needs <rect id="bg"> and at least one top-level <g id="layer-NAME">')
    return root


def strip(root, keep, fx):
    """Copy of root with only the top-level elements keep() accepts, with or without fx."""
    out = copy.deepcopy(root)
    for el in list(out):
        if tag(el) not in ("defs", "style") and not keep(el):
            out.remove(el)
    if not fx:
        for parent in list(out.iter()):
            for el in list(parent):
                if "fx" in (el.get("class") or "").split():
                    parent.remove(el)
    return out


SHAPES = {"path", "use", "circle", "ellipse", "rect", "line", "polyline", "polygon"}


def only_cut(root):
    """Copy of the layers holding just the class="cut" artwork."""
    out = strip(root, is_layer, fx=False)
    def prune(el):
        for kid in list(el):
            if tag(kid) == "defs" or "cut" in (kid.get("class") or "").split():
                continue
            if tag(kid) in SHAPES:
                el.remove(kid)
            else:
                prune(kid)
    prune(out)
    return out


def render(root, size):
    data = ET.tostring(root)
    with tempfile.TemporaryDirectory() as d:
        src, dst = pathlib.Path(d, "i.svg"), pathlib.Path(d, "o.png")
        src.write_bytes(data)
        if shutil.which("resvg"):
            cmd = ["resvg", "-w", str(size), "-h", str(size), str(src), str(dst)]
        elif shutil.which("rsvg-convert"):
            cmd = ["rsvg-convert", "-w", str(size), "-h", str(size), "-o", str(dst), str(src)]
        else:
            sys.exit("No SVG renderer. Run: brew install resvg")
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"render failed: {r.stderr.strip()}")
        return Image.open(dst).convert("RGBA")


def is_layer(el):
    return (el.get("id") or "").startswith("layer-")


def squircle(img):
    n = 512
    pts = []
    for i in range(720):
        t = math.pi * i / 360
        c, s = math.cos(t), math.sin(t)
        pts.append((n + n * math.copysign(abs(c) ** 0.4, c), n + n * math.copysign(abs(s) ** 0.4, s)))
    m = Image.new("L", (1024, 1024), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    out = img.convert("RGBA")
    out.putalpha(m.resize(img.size, Image.LANCZOS))
    return out


def font(size):
    wide = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"  # app names come in every script
    if pathlib.Path(wide).exists():
        return ImageFont.truetype(wide, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


# ---------- check ----------

def lum(rgb):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def cmd_check(a):
    failed = False
    for path in a.svg:
        root, bad, warn = load(path), [], []
        if (root.get("viewBox") or "").split() != ["0", "0", "1024", "1024"]:
            bad.append('viewBox must be "0 0 1024 1024"')
        for el in root:
            if tag(el) not in ("defs", "style", "title", "desc", "") and el.get("id") != "bg" and not is_layer(el) \
                    and "fx" not in (el.get("class") or "").split():
                bad.append(f"<{tag(el)}> is outside bg, layer-* and fx, so exports will drop it")
        flat = strip(root, lambda e: e.get("id") == "bg" or is_layer(e), fx=False)
        for el in flat.iter():
            if tag(el) in ("text", "image"):
                bad.append(f"<{tag(el)}> in artwork: draw it as paths")
            if el.get("filter") or el.get("mask"):
                bad.append("filter or mask on a non-fx shape: Icon Composer needs hard vector shapes")
        full = render(root, 256)
        if full.getchannel("A").getextrema()[0] < 255:
            bad.append("tile is not opaque and full-bleed (do not draw rounded corners)")
        fg = render(strip(root, is_layer, fx=False), 256)
        box = fg.getchannel("A").point(lambda v: 255 * (v > 128)).getbbox()
        if not box:
            sys.exit(f"{path}: layers render empty")
        x0, y0, x1, y1 = (v / 256 for v in box)
        side, dx, dy = max(x1 - x0, y1 - y0), (x0 + x1) / 2 - 0.5, (y0 + y1) / 2 - 0.5
        bleeds = min(x0, y0) <= 0.01 or max(x1, y1) >= 0.99
        print(f"\n{path}")
        print(f"  subject: {x1-x0:.0%} x {y1-y0:.0%}, box centre off by {dx:+.1%}, {dy:+.1%}" + (", bleeds off the tile" if bleeds else ""))
        if not bleeds:
            if not 0.6 <= side <= 0.8:
                warn.append(f"longest side {side:.0%}; aim for 62-77%, 60-80% is accepted")
            if max(abs(dx), abs(dy)) > 0.03:
                warn.append("box centre is over 3% off; keep it only if the visual mass needs it")
        # Edge contrast: colours just inside vs just outside the silhouette.
        flat_px = render(flat, 256).convert("RGB")
        m = fg.getchannel("A").point(lambda v: 255 * (v > 128))
        inner = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(9)))
        outer = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m)
        def mean(mask):
            return ImageStat.Stat(flat_px, mask).mean if mask.getbbox() else None
        i, o = mean(inner), mean(outer)
        if i and o:
            hi, lo = sorted((lum(i), lum(o)), reverse=True)
            ratio = (hi + 0.05) / (lo + 0.05)
            print(f"  silhouette contrast: {ratio:.1f}:1")
            if ratio < 2:
                warn.append(f"silhouette contrast {ratio:.1f}:1; it may vanish in greyscale and tinted modes")
        for w in warn:
            print("  WARN", w)
        for b in dict.fromkeys(bad):
            print("  FAIL", b)
        if not bad and not warn:
            print("  structure ok - this says nothing about the drawing, look at the sheet")
        failed |= bool(bad)
    sys.exit(failed)


# ---------- sheet ----------

def silhouette(root, size):
    fg = render(strip(root, is_layer, fx=False), size)
    out = Image.new("RGB", (size, size), "white")
    out.paste("black", mask=fg.getchannel("A"))
    return out


def cmd_sheet(a):
    hero, pad = 360, 32
    small_w = sum(SIZES) + 16 * (len(SIZES) - 1)
    W = pad + hero + pad + small_w + pad + 180 + 16 + 180 + pad
    H = hero + 2 * pad + 28
    sheet = Image.new("RGB", (W, H * len(a.svg)), "#ececec")
    d = ImageDraw.Draw(sheet)
    for n, path in enumerate(a.svg):
        root, y = load(path), n * H + pad
        img = squircle(render(root, 1024))
        sheet.paste(img.resize((hero, hero), Image.LANCZOS), (pad, y), img.resize((hero, hero), Image.LANCZOS))
        d.text((pad, y + hero + 8), pathlib.Path(path).stem, fill="#333", font=font(20))
        x0 = pad + hero + pad
        for row, back in enumerate(("#f7f7f7", "#101014")):
            top = y + row * (hero // 2)
            d.rectangle([x0 - 12, top, x0 + small_w + 12, top + hero // 2], fill=back)
            x = x0
            for s in SIZES:
                t = img.resize((s, s), Image.LANCZOS)
                sheet.paste(t, (x, top + (hero // 2 - s) // 2), t)
                x += s + 16
        x = x0 + small_w + pad
        grey = ImageOps.grayscale(render(root, 180).convert("RGB")).convert("RGB")
        g = squircle(grey)
        sheet.paste(g, (x, y), g)
        sheet.paste(silhouette(root, 180), (x + 196, y))
        tiny = img.resize((29, 29), Image.LANCZOS).resize((174, 174), Image.NEAREST)
        sheet.paste(tiny, (x, y + 186), tiny)
        d.text((x + 196, y + 186), "greyscale | silhouette\n29 px, enlarged", fill="#555", font=font(15))
    sheet.save(a.out)
    print(a.out)


# ---------- shelf ----------

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()


def cmd_shelf(a):
    q = urllib.parse.urlencode({"term": a.term, "entity": "software", "limit": 23, "country": a.country})
    apps = json.loads(fetch("https://itunes.apple.com/search?" + q))["results"]
    if not apps:
        sys.exit(f"no App Store results for {a.term!r}")
    with ThreadPoolExecutor(6) as ex:
        icons = list(ex.map(lambda r: Image.open(io.BytesIO(fetch(r["artworkUrl100"].replace("100x100", "256x256")))).convert("RGBA"), apps))
    cells = [(squircle(i.resize((160, 160), Image.LANCZOS)), r["trackName"]) for i, r in zip(icons, apps)]
    for n, path in enumerate(a.svg):  # scatter candidates among the competitors
        cells.insert(min(8 + n * 5, len(cells)), (squircle(render(load(path), 320)).resize((160, 160), Image.LANCZOS), f"> {pathlib.Path(path).stem}"[:20]))
    cols, cw, ch = 6, 200, 214
    sheet = Image.new("RGB", (cols * cw, -(-len(cells) // cols) * ch), "#f2f2f4")
    d = ImageDraw.Draw(sheet)
    for n, (img, name) in enumerate(cells):
        x, y = n % cols * cw + 20, n // cols * ch + 16
        sheet.paste(img, (x, y), img)
        while d.textlength(name, font=font(14)) > 170:
            name = name[:-1]
        d.text((x, y + 166), name, fill="#333", font=font(14))
    sheet.save(a.out)
    print(a.out)


# ---------- export ----------

def srgb(hexv):
    h = hexv.strip().lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    if len(h) != 6:
        sys.exit(f"background colours must be hex, got {hexv!r}")
    return "extended-srgb:" + ",".join(f"{int(h[i:i+2], 16)/255:.5f}" for i in (0, 2, 4)) + ",1.00000"


def fill_json(cols):
    return {"solid": srgb(cols[0])} if len(cols) == 1 else {"linear-gradient": [srgb(cols[0]), srgb(cols[-1])]}


def bg_colours(root):
    bg = next(e for e in root if e.get("id") == "bg")
    fill = bg.get("fill") or sys.exit("bg needs a fill attribute")
    if not fill.startswith("url("):
        return [fill], bg.get("data-dark")
    gid = fill[5:-1].strip("'\"")
    grad = next((e for e in root.iter() if e.get("id") == gid), None)
    stops = [s.get("stop-color") for s in (grad if grad is not None else []) if tag(s) == "stop"]
    if len(stops) < 2 or None in stops:
        sys.exit("bg gradient needs stop-color attributes on every stop")
    return stops, bg.get("data-dark")


def ictool():
    hits = sorted(pathlib.Path("/Applications").glob("Xcode*.app/Contents/Applications/Icon Composer.app/Contents/Executables/ictool"))
    return hits[-1] if hits else None


def cmd_export(a):
    root, out = load(a.svg), pathlib.Path(a.out)
    name = a.name or pathlib.Path(a.svg).stem
    bundle = out / f"{name}.icon"
    if bundle.exists():
        if not a.force:
            sys.exit(f"{bundle} exists and may hold Icon Composer tuning. Pass --force to replace it.")
        shutil.rmtree(bundle)
    out.mkdir(parents=True, exist_ok=True)
    render(root, 1024).convert("RGB").save(out / f"{name}-1024.png")
    # Icon Composer bundle: flat layers, top layer first, system draws the lighting.
    (bundle / "Assets").mkdir(parents=True)
    groups = []
    for el in root:
        if is_layer(el):
            lid = el.get("id")[6:]
            one = strip(root, lambda e, i=el.get("id"): e.get("id") == i, fx=False)
            (bundle / "Assets" / f"{lid}.svg").write_bytes(ET.tostring(one))
            groups.insert(0, {"layers": [{"image-name": f"{lid}.svg", "name": lid}],
                              "shadow": {"kind": "neutral", "opacity": 0.5},
                              "translucency": {"enabled": False, "value": 0.5}})
    cols, dark = bg_colours(root)
    doc = {"groups": groups, "supported-platforms": {"squares": ["iOS"]}}
    if dark:
        doc["fill-specializations"] = [{"value": fill_json(cols)},
                                       {"appearance": "dark", "value": fill_json(dark.split(","))}]
    else:
        doc["fill"] = fill_json(cols)
    (bundle / "icon.json").write_text(json.dumps(doc, indent=2) + "\n")
    # Android adaptive icon: 108dp canvas at 4x, the 72dp centre is what a launcher shows.
    # Widening the viewBox keeps artwork that bleeds past the tile, so parallax shows no cut edge.
    def android(wide):
        wide.set("viewBox", "-256 -256 1536 1536")
        return render(wide, 432)
    fg = android(strip(root, is_layer, fx=True))
    fg.save(out / "android-foreground.png")
    back = render(strip(root, lambda e: e.get("id") == "bg", fx=False), 432)
    back.convert("RGB").save(out / "android-background.png")
    mono = Image.new("RGBA", (432, 432))
    solid, cut = (android(r).getchannel("A") for r in (strip(root, is_layer, fx=False), only_cut(root)))
    mono.paste((255, 255, 255, 255), mask=ImageChops.subtract(solid, cut))
    mono.save(out / "android-monochrome.png")
    tool, shots = ictool(), [None] * len(RENDITIONS)
    def shot(tmp, r):
        f = pathlib.Path(tmp, r + ".png")
        cmd = [str(tool), str(bundle), "--export-image", "--output-file", str(f), "--platform", "iOS",
               "--rendition", r, "--width", "300", "--height", "300", "--scale", "1"]
        if r.startswith("Tinted"):
            cmd += ["--tint-color", "0.6", "--tint-strength", "0.75"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if f.exists():
            return Image.open(f).convert("RGBA")
        sys.stderr.write(f"{r}: {p.stderr or p.stdout}\n")
    if tool:
        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as ex:
            shots = list(ex.map(lambda r: shot(tmp, r), RENDITIONS))
    # Android as a launcher shows it: the 288 px centre under a circle, colour then themed.
    circle = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(circle).ellipse([0, 0, 299, 299], fill=255)
    def launcher(base, top):
        img = Image.alpha_composite(base, top).crop((72, 72, 360, 360)).resize((300, 300), Image.LANCZOS)
        img.putalpha(circle)
        return img
    cells = list(zip(RENDITIONS, shots)) + [
        ("Android", launcher(back, fg)), ("Android themed", launcher(Image.new("RGBA", (432, 432), "#23405e"), mono))]
    sheet = Image.new("RGB", (4 * 340, 2 * 370), "#8fa3b8")
    d = ImageDraw.Draw(sheet)
    for n, (r, img) in enumerate(cells):
        x, y = n % 4 * 340 + 20, n // 4 * 370 + 20
        if img:
            sheet.paste(img, (x, y), img)
        d.text((x, y + 308), r if img else r + ": not rendered", fill="black", font=font(18))
    sheet.save(out / "appearances.png")
    print(*sorted(str(p) for p in out.iterdir()), sep="\n")
    if not tool:
        print("ictool not found (needs Xcode 26+): iOS appearances were NOT rendered")
    elif not all(shots):
        sys.exit("some iOS appearances failed to render")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    c = s.add_parser("check", help="lint structure, size, centring, contrast"); c.add_argument("svg", nargs="+"); c.set_defaults(f=cmd_check)
    c = s.add_parser("sheet", help="size ladder, greyscale, silhouette"); c.add_argument("svg", nargs="+"); c.add_argument("-o", "--out", default="sheet.png"); c.set_defaults(f=cmd_sheet)
    c = s.add_parser("shelf", help="place candidates among live App Store results"); c.add_argument("svg", nargs="*", help="leave out to see the category alone"); c.add_argument("--term", required=True, help="generic category words, never an unreleased app name"); c.add_argument("--country", default="us"); c.add_argument("-o", "--out", default="shelf.png"); c.set_defaults(f=cmd_shelf)
    c = s.add_parser("export", help="1024 PNG, .icon bundle + appearances, Android layers"); c.add_argument("svg"); c.add_argument("-o", "--out", default="export"); c.add_argument("--name"); c.add_argument("--force", action="store_true", help="replace an existing .icon"); c.set_defaults(f=cmd_export)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
