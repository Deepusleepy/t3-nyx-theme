import json
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APPEARANCES = tuple((theme, mode) for theme in ("nyx", "nyx-plus", "nyxmas") for mode in ("dark", "light"))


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
            --input: {colors['input']};
            --glass-opacity: 40%;
          }}
          body {{ margin: 0; background: red; }}
          @layer utilities {{
            [data-slot="composer-shell"], [data-composer-banner-surface] {{
              position: relative;
              height: 96px;
            }}
            [data-slot="composer-shell"]::before, [data-composer-banner-surface]::before {{
              content: "";
              position: absolute;
              inset: 0;
              background-color: color-mix(in srgb, var(--chat-composer-glass-surface, var(--surface-raised)) var(--glass-opacity), transparent);
              backdrop-filter: var(--glass-backdrop-filter, blur(16px));
            }}
            .dropdown-glass, .dialog-glass, .surface-glass, .alert-glass {{
              height: 48px;
              background: color-mix(in srgb, var(--background) var(--glass-opacity), transparent);
              backdrop-filter: var(--glass-backdrop-filter, blur(16px));
            }}
            .backdrop-blur-md {{ backdrop-filter: blur(12px); }}
          }}
          {data['css']}
        </style>
        <div data-side-chat-pane>
          <div data-chat-canvas>
            <div class="messages-timeline-scroll"></div>
            <div id="composer" data-slot="composer-shell"></div>
          </div>
        </div>
        <div id="notice" data-composer-banner-surface="detached"></div>
        <div id="menu" class="dropdown-glass" data-slot="menu-popup"></div>
        <div id="dialog" class="dialog-glass"></div>
        <div id="tooltip" class="surface-glass"></div>
        <div id="alert" class="alert-glass"></div>
        <button id="button" class="surface-glass backdrop-blur-md"></button>
    """)


def glass_styles(page):
    return page.locator("[id]").evaluate_all("""elements => Object.fromEntries(elements.map(el => {
        const pseudo = el.matches('[data-slot="composer-shell"], [data-composer-banner-surface]')
        const style = getComputedStyle(el, pseudo ? '::before' : null)
        return [el.id, {blur: style.backdropFilter, color: style.backgroundColor}]
    }))""")


class GlassTest(unittest.TestCase):
    def test_static_glass_follows_tint_but_hides_content(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 390, "height": 384}, device_scale_factor=2)
            for theme, mode in APPEARANCES:
                with self.subTest(theme=theme, mode=mode):
                    render(page, theme, mode)
                    tinted = glass_styles(page)
                    for name, style in tinted.items():
                        self.assertEqual(style["blur"], "none", name)
                    before = Image.open(BytesIO(page.screenshot())).convert("RGB")
                    page.evaluate("document.body.style.background = 'lime'")
                    after = Image.open(BytesIO(page.screenshot())).convert("RGB")
                    for _, peak in ImageChops.difference(before, after).getextrema():
                        self.assertLessEqual(peak, 2)
                    page.evaluate("document.documentElement.style.setProperty('--glass-opacity', '100%')")
                    solid = glass_styles(page)
                    for name in ("composer", "menu", "dialog", "tooltip", "alert", "button"):
                        self.assertNotEqual(tinted[name]["color"], solid[name]["color"], name)
            browser.close()
