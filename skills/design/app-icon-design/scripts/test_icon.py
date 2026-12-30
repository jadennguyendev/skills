"""Run: python3 test_icon.py (needs Pillow and resvg or rsvg-convert). No network, no Xcode."""
import contextlib, io, json, pathlib, subprocess, sys, tempfile, unittest

from PIL import Image

import icon

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<defs><linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff0000"/><stop offset="1" stop-color="#0000ff"/></linearGradient></defs>
<rect id="bg" width="1024" height="1024" fill="url(#t)" data-dark="#101010"/>
<g id="layer-body"><rect class="fx" width="1024" height="1024" fill="#00ff00"/>
<rect x="162" y="162" width="700" height="700" fill="#ffffff"/>
<circle class="cut" cx="512" cy="512" r="100" fill="#000000"/></g>
<g id="layer-badge"><circle cx="250" cy="250" r="40" fill="#ffff00"/></g></svg>"""


class IconTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.tmp = pathlib.Path(self.dir.name)
        self.svg = self.tmp / "a.svg"
        self.svg.write_text(SVG)
        self.tool, icon.ictool = icon.ictool, lambda: None  # keep the test independent of Xcode
        self.addCleanup(setattr, icon, "ictool", self.tool)

    def export(self, force=False):
        with contextlib.redirect_stdout(io.StringIO()):
            icon.cmd_export(icon.argparse.Namespace(svg=str(self.svg), out=str(self.tmp / "out"), name=None, force=force))
        return self.tmp / "out"

    def check(self, svg):
        self.svg.write_text(svg)
        return subprocess.run([sys.executable, icon.__file__, "check", str(self.svg)], capture_output=True, text=True)

    def test_bundle_is_flat_and_top_layer_first(self):
        bundle = self.export() / "a.icon"
        doc = json.loads((bundle / "icon.json").read_text())
        self.assertEqual([g["layers"][0]["name"] for g in doc["groups"]], ["badge", "body"])
        self.assertNotIn("fx", (bundle / "Assets" / "body.svg").read_text())
        self.assertEqual(doc["fill-specializations"][1]["appearance"], "dark")

    def test_png_is_opaque_and_themed_icon_has_the_hole(self):
        out = self.export()
        with Image.open(out / "a-1024.png") as png:
            self.assertEqual(png.mode, "RGB")
        alpha = Image.open(out / "android-monochrome.png").getchannel("A")
        self.assertEqual(alpha.getpixel((216, 216)), 0)    # painted feature becomes a hole
        self.assertEqual(alpha.getpixel((216, 150)), 255)  # body stays

    def test_existing_bundle_stops_export_before_anything_is_written(self):
        png = self.export() / "a-1024.png"
        png.write_bytes(b"old")
        with self.assertRaises(SystemExit):
            self.export()
        self.assertEqual(png.read_bytes(), b"old")
        self.export(force=True)
        self.assertNotEqual(png.read_bytes(), b"old")

    def test_check_fails_on_artwork_the_export_would_drop_or_cannot_use(self):
        self.assertEqual(self.check(SVG).returncode, 0)
        loose = self.check(SVG.replace("</svg>", '<path d="M0 0h9v9z"/></svg>'))
        text = self.check(SVG.replace("</g></svg>", "<text>A</text></g></svg>"))
        self.assertIn("exports will drop it", loose.stdout)
        self.assertIn("<text> in artwork", text.stdout)
        self.assertEqual((loose.returncode, text.returncode), (1, 1))


if __name__ == "__main__":
    unittest.main()
