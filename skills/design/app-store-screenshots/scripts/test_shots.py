"""Run: python3 test_shots.py (needs Pillow and a Chromium browser). No network."""
import pathlib, shutil, subprocess, sys, tempfile, unittest

from PIL import Image, ImageChops

import shots

HEAD = '<link rel="stylesheet" href="base.css"><style>h1{position:absolute;left:60px;top:60px;width:320px;font:900 56px/1 Arial;color:#111}'
UI = '<div data-ui style="position:absolute;left:60px;top:300px;width:320px;height:600px;background:#246"></div>'


def page(target, n, panels, css="", across=""):
    body = "".join(f'<section class="panel" style="--i:{i}" data-pattern="{p[0]}">{p[1]}</section>' for i, p in enumerate(panels))
    return f'<!doctype html><meta charset="utf-8">{HEAD}{css}</style><body data-target="{target}" data-panels="{n}"><div class="strip" style="background:#fff">{across}{body}</div></body>'


class ShotsTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = pathlib.Path(d.name)
        shutil.copy(shots.HERE.parent / "assets/base.css", self.tmp)

    def render(self, html, *extra):
        (self.tmp / "t.html").write_text(html, encoding="utf-8")
        r = subprocess.run([sys.executable, shots.__file__, "render", str(self.tmp / "t.html"), "-o", str(self.tmp / "out"), *extra], capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        return r, self.tmp / "out/t"

    def test_clean_set_passes_with_exact_opaque_files(self):
        r, out = self.render(page("iphone", 3, [("a", f"<h1 data-headline>Pets become cards</h1>{UI}")] * 2 + [("b", f"<h1 data-headline>Send a pack</h1>{UI}")]), "--also", "1206x2622")
        self.assertEqual((r.returncode, "WARN  " in r.stdout), (0, False), r.stdout + r.stderr)
        for name, size in (("01.png", (1320, 2868)), ("03.png", (1320, 2868)), ("1206x2622/02.png", (1206, 2622))):
            with Image.open(out / name) as img:
                self.assertEqual((img.size, img.mode), (size, "RGB"))
        self.assertTrue((out / "review.png").exists())

    def test_faults_are_reported(self):
        panels = [("a", "<h1 data-headline style='left:300px;white-space:nowrap'>Only $4.99 today</h1>"),
                  ("a", "<h1 data-headline style='font-size:20px;color:#ddd'>The app of the day for all of your very many pets</h1>"),
                  ("a", f"{UI}<img src='gone.png'>")]
        r, _ = self.render(page("iphone", 3, panels))
        self.assertEqual(r.returncode, 1)
        for text in ("price or discount", "cut by a panel edge", "an Apple recognition", "weak at thumbnail size", "is hard to read", "12 words",
                     "gone.png", "1 of 3 panels show real app UI", "third 'a' in a row", "panel 3: no data-headline"):
            self.assertIn(text, r.stdout)

    def test_short_set_is_flagged_and_a_new_page_brings_its_styles(self):
        r, _ = self.render(page("iphone", 5, [(str(i % 2), f"<h1 data-headline>Pets {i}</h1>{UI}") for i in range(5)]))
        self.assertIn("5 panels, a full set has 8", r.stdout)
        out = self.tmp / "new/iphone.html"
        subprocess.run([sys.executable, shots.__file__, "new", str(out)], check=True, capture_output=True)
        self.assertIn('data-panels="8"', out.read_text())
        self.assertTrue((out.parent / "kit.css").exists())

    def test_new_pages_render_clean_and_an_asset_keeps_its_transparency(self):
        for target in ("iphone", "search"):
            subprocess.run([sys.executable, shots.__file__, "new", str(self.tmp / f"{target}.html"), "--target", target, "--panels", "1"], check=True, capture_output=True)
        r = subprocess.run([sys.executable, shots.__file__, "render", str(self.tmp / "iphone.html"), str(self.tmp / "search.html"), "-o", str(self.tmp / "o")], capture_output=True, text=True)
        self.assertEqual((r.returncode, "WARN  " in r.stdout), (0, False), r.stdout + r.stderr)
        (self.tmp / "a.html").write_text('<body style="background:#0f0"><div class="asset" style="position:absolute;left:50px;top:1500px;width:100px;height:140px;border-radius:30px;background:#c33"></div>')
        subprocess.run([sys.executable, shots.__file__, "asset", str(self.tmp / "a.html"), "-o", str(self.tmp / "a.png"), "--scale", "2", "--pad", "10"], check=True, capture_output=True)
        with Image.open(self.tmp / "a.png") as img:
            self.assertEqual((img.size, img.getpixel((2, 2))[3], img.getpixel((120, 160))), ((240, 320), 0, (204, 51, 51, 255)))

    def test_cutout_fills_pinholes_but_keeps_real_gaps(self):
        photo, cut = Image.new("RGB", (600, 600), "#c33"), Image.new("RGBA", (600, 600), "#c33")
        clear = Image.new("L", (600, 600), 0)
        clear.paste(255, (100, 100, 500, 500))
        clear.paste(0, (150, 150, 160, 160))   # pinhole
        clear.paste(0, (300, 300, 380, 420))   # gap between arm and body
        cut.putalpha(clear)
        out, filled = shots.clean_cutout(photo, cut)
        self.assertEqual(filled, 1)
        at = lambda x, y: out.getpixel((x - 101, y - 101))[3]
        self.assertGreater(at(155, 155), 250)
        self.assertEqual(at(340, 360), 0)
        self.assertLess(abs(out.width - 398), 4)

    def test_missing_font_file_fails(self):
        r, _ = self.render(page("iphone", 1, [("a", f"<h1 data-headline style='font-family:X'>Pets</h1>{UI}")], "@font-face{font-family:X;src:url(no.ttf)}"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("font did not load", r.stdout)

    def test_glass_over_a_seam_has_no_step_in_a_ten_panel_set(self):
        stripes = "repeating-linear-gradient(90deg,#f00 0 47px,#00f 47px 118px)"
        glass = "".join(f'<div class="across" style="z-index:2;left:{s * 440 - 200}px;top:300px;width:400px;height:200px;backdrop-filter:blur(40px)"></div>' for s in range(1, 10))
        html = page("iphone", 10, [("", "")] * 10, across=f'<div class="across" style="inset:0;background:{stripes}"></div>{glass}')
        _, out = self.render(html)
        files = [Image.open(out / f"{i:02}.png") for i in range(1, 11)]
        for a, b in zip(files, files[1:]):
            step = ImageChops.difference(a.crop((1319, 1000, 1320, 1400)), b.crop((0, 1000, 1, 1400)))
            self.assertLess(max(hi for _, hi in step.getextrema()), 6)

    def test_creative_asset_keeps_words_in_the_safe_area(self):
        for x, code in ((600, 0), (100, 1)):
            r, out = self.render(page("header", 1, [("", f"<h1 data-headline style='left:{x}px;top:300px;font-size:110px;width:700px'>Pets become cards</h1>")]))
            self.assertEqual(r.returncode, code, r.stdout)
            with Image.open(out / "header.png") as img:
                self.assertEqual((img.size, img.mode), ((3840, 1646), "RGB"))

    def test_words_over_art_are_judged_by_what_is_behind_the_letters(self):
        art = '<div style="position:absolute;left:150px;top:0;width:290px;height:300px;background:#f5d060"></div>'
        for back, weak in ((art, True), ("", False)):
            r, _ = self.render(page("iphone", 1, [("a", f"{back}<h1 data-headline style='color:#fff'>Pets become cards</h1>{UI}")], ".strip{background:#2b4cff!important}"))
            self.assertEqual("is hard to read" in r.stdout, weak, r.stdout)

    def test_letters_under_art_are_seen_and_a_small_overlap_is_not(self):
        for left, level in ((330, None), (232, "WARN"), (60, "FAIL")):
            art = f'<div style="position:absolute;z-index:3;left:{left}px;top:0;width:300px;height:125px;background:#c33"></div>'
            r, _ = self.render(page("iphone", 1, [("a", f"<h1 data-headline style='white-space:nowrap'>Petcards<br>makes cards</h1>{art}{UI}")]))
            line = next((l for l in r.stdout.splitlines() if "do not show" in l and "Petcards" in l), "")
            self.assertEqual(line.split()[:1], [level] if level else [], r.stdout)
            self.assertNotIn('"makes"', r.stdout)

    def test_an_outline_counts_as_contrast(self):
        for stroke, weak in (("-webkit-text-stroke:7px #14161d;paint-order:stroke fill", False), ("", True)):
            r, _ = self.render(page("iphone", 1, [("a", f"<h1 data-headline style='color:#fff1c9;{stroke}'>Give him twenty</h1>{UI}")], ".strip{background:#f2b443!important}"))
            self.assertEqual("is hard to read" in r.stdout, weak, r.stdout)
            self.assertNotIn("do not show", r.stdout)

    def test_block_lines_are_measured_by_their_letters(self):
        r, _ = self.render(page("iphone", 1, [("a", f"<h1 data-headline style='left:10px;width:420px;text-align:center'><b style='display:block'>Pets</b><b style='display:block'>as cards</b></h1>{UI}")]))
        self.assertNotIn("closer than 5%", r.stdout)

    def test_sliver_over_a_seam_is_seen_and_a_transparent_margin_is_not(self):
        for color, seen in (("#c00", True), ("transparent", False)):
            across = f'<div class="across" style="left:200px;top:500px;width:246px;height:200px;background:{color}"></div>'
            r, _ = self.render(page("iphone", 2, [("", "")] * 2, across=across))
            self.assertEqual("sliver" in r.stdout, seen, r.stdout)

    def test_app_in_use_blocks_a_full_set_but_not_a_draft(self):
        for n, code in ((3, 0), (4, 1)):
            r, _ = self.render(page("iphone", n, [("", "<h1 data-headline>Pets become cards</h1>")] * n))
            self.assertEqual(r.returncode, code, r.stdout)
            self.assertIn(("NOTE" if n == 3 else "FAIL") + f"  set: 0 of {n} panels show real app UI", r.stdout)

    def test_google_play_rules_differ(self):
        r, _ = self.render(page("play-phone", 1, [("a", f"<h1 data-headline style='left:30px;width:300px;font-size:40px'>Best app for iPhone</h1>{UI}")]))
        for text in ("ranking or performance claim", "an Apple name", "data-alt has 0"):
            self.assertIn(text, r.stdout)


if __name__ == "__main__":
    unittest.main()
