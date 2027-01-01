import json
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageColor
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APPEARANCES = tuple((theme, mode) for theme in ("nyx", "nyx-plus", "nyxmas") for mode in ("dark", "light"))


class PinnedSurfaceTest(unittest.TestCase):
    def test_pinned_cells_cover_scrolling_content_with_the_theme_surface(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 160, "height": 160})
            for theme, mode in APPEARANCES:
                data = json.loads((ROOT / f"{theme}.json").read_text())
                colors = data.get("variants", {}).get(mode, data["colors"])
                page.set_content(f"""
                    <!doctype html>
                    <html class="{mode}">
                    <style>
                      :root {{
                        --background: {colors['canvas']};
                        --card: {colors['surface']};
                        --muted: {colors['muted']};
                      }}
                      body {{ margin: 0; background: linear-gradient(to right, red 50%, lime 50%); }}
                      .bg-background {{ background: var(--background); height: 40px; }}
                      .sticky {{ position: sticky; left: 0; }}
                      {data['css']}
                    </style>
                    <div data-settings-page-scroll>
                      <table style="width:100%; border-spacing:0"><tr><td class="sticky bg-background"></td></tr></table>
                    </div>
                    <div data-workspace-area="panel">
                      <div class="sticky bg-background"></div>
                      <div role="rowheader" class="bg-background"></div>
                    </div>
                """)
                pixels = Image.open(BytesIO(page.screenshot())).convert("RGB")
                for y, label in ((20, "Client"), (60, "file header"), (100, "row number")):
                    with self.subTest(theme=theme, mode=mode, label=label):
                        color = pixels.getpixel((20, y))
                        self.assertEqual(color, pixels.getpixel((140, y)))
                        self.assertNotEqual("#%02x%02x%02x" % color, colors["canvas"])
                card = ImageColor.getrgb(colors["surface"])
                canvas = ImageColor.getrgb(colors["canvas"])
                expected = tuple((a + b) / 2 for a, b in zip(card, canvas))
                for actual, target in zip(pixels.getpixel((20, 20)), expected):
                    self.assertAlmostEqual(actual, target, delta=1)
            browser.close()
