import json
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def render(page, theme, mode):
    data = json.loads((ROOT / f"{theme}.json").read_text())
    colors = data.get("variants", {}).get(mode, data["colors"])
    page.set_content(f"""
        <!doctype html>
        <html class="{mode}">
        <style>
          :root {{
            --background: {colors['canvas']};
            --surface-raised: {colors['surfaceRaised']};
            --card: {colors['surface']};
            --glass-opacity: 40%;
          }}
          body {{ margin: 0; background: red; }}
          [data-slot="composer-shell"] {{ position: relative; height: 112px; }}
          [data-slot="composer-shell"]::before {{
            content: "";
            position: absolute;
            inset: 0;
            background-color: color-mix(in srgb, var(--chat-composer-glass-surface, var(--card)) var(--glass-opacity), transparent);
            backdrop-filter: var(--glass-backdrop-filter, blur(16px));
          }}
          .dropdown-glass {{
            height: 88px;
            background: color-mix(in srgb, var(--card) var(--glass-opacity), transparent);
            backdrop-filter: var(--glass-backdrop-filter, blur(16px));
          }}
          {data['css']}
        </style>
        <div data-side-chat-pane>
          <div data-chat-canvas>
            <div class="messages-timeline-scroll"></div>
            <div data-slot="composer-shell"></div>
          </div>
        </div>
        <div class="dropdown-glass" data-slot="menu-popup"></div>
    """)


class GlassTest(unittest.TestCase):
    def test_composer_and_menu_stay_stable_over_changing_content(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 390, "height": 200}, device_scale_factor=2)
            for theme, mode in (("nyx", "dark"), ("nyx-plus", "dark"), ("nyxmas", "dark"), ("nyxmas", "light")):
                with self.subTest(theme=theme, mode=mode):
                    render(page, theme, mode)
                    for selector, pseudo in (('[data-slot="composer-shell"]', "::before"), (".dropdown-glass", None)):
                        blur = page.locator(selector).evaluate("(el, ps) => getComputedStyle(el, ps).backdropFilter", pseudo)
                        self.assertEqual(blur, "none")
                    before = Image.open(BytesIO(page.screenshot())).convert("RGB")
                    page.evaluate("document.body.style.background = 'lime'")
                    after = Image.open(BytesIO(page.screenshot())).convert("RGB")
                    for _, peak in ImageChops.difference(before, after).getextrema():
                        self.assertLessEqual(peak, 2)
                    self.assertNotEqual(before.getpixel((30, 100)), before.getpixel((750, 100)))
            browser.close()
