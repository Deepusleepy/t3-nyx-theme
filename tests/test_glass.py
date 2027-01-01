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
            --popover: {colors['surfaceOverlay']};
            --glass-blur: 16px;
            --glass-opacity: 40%;
          }}
          body {{ margin: 0; }}
          @layer utilities {{
            [data-slot="composer-shell"], [data-slot="composer-host"], [data-composer-banner-surface] {{
              position: relative;
              height: 80px;
            }}
            [data-chat-composer-surface] {{
              position: relative;
              width: 64px;
              height: 40px;
            }}
            [data-slot="composer-shell"]:not([data-context-row])::before,
            [data-slot="composer-host"]::before, [data-composer-banner-surface]::before {{
              content: "";
              position: absolute;
              inset: 0;
              background-color: color-mix(in srgb, var(--surface-raised) var(--glass-opacity), transparent);
              backdrop-filter: var(--glass-backdrop-filter, blur(var(--glass-blur)) saturate(1.08));
            }}
            .dropdown-glass, .dialog-glass, .surface-glass, .alert-glass {{
              height: 80px;
              background: color-mix(in srgb, var(--background) var(--glass-opacity), transparent);
              backdrop-filter: var(--glass-backdrop-filter, blur(var(--glass-blur)));
            }}
          }}
          {data['css']}
        </style>
        <div data-side-chat-pane>
          <div data-chat-canvas>
            <div class="messages-timeline-scroll"></div>
            <div id="side" data-slot="composer-shell">
              <div data-chat-composer-surface contenteditable="true"></div>
            </div>
          </div>
        </div>
        <div data-chat-canvas>
          <div data-slot="composer-shell" data-context-row>
            <div id="home" data-slot="composer-host"></div>
          </div>
          <div id="details" class="dropdown-glass" data-thread-details-card></div>
        </div>
        <div id="notice" data-composer-banner-surface="detached"></div>
        <div id="menu" class="dropdown-glass" data-slot="menu-popup"></div>
        <div id="dialog" class="dialog-glass"></div>
        <div id="tooltip" class="surface-glass"></div>
        <div id="alert" class="alert-glass"></div>
    """)


def capture(page, background):
    page.evaluate("value => document.body.style.background = value", background)
    return Image.open(BytesIO(page.screenshot())).convert("RGB")


def peak(image):
    return max(high for low, high in image.getextrema())


class GlassTest(unittest.TestCase):
    def test_glass_tracks_the_scene_and_softens_detail_until_fully_opaque(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 390, "height": 640})
            for theme, mode in APPEARANCES:
                with self.subTest(theme=theme, mode=mode):
                    render(page, theme, mode)
                    regions = page.locator("[id]").evaluate_all("""elements => elements.map(el => {
                        const y = el.getBoundingClientRect().top
                        return [el.id, [80, y + 30, 310, y + 50]]
                    })""")
                    scene = ImageChops.difference(capture(page, "red"), capture(page, "lime"))
                    striped = capture(page, "repeating-linear-gradient(90deg, red 0 3px, lime 3px 6px)")
                    detail = ImageChops.difference(striped, ImageChops.offset(striped, 3, 0))
                    grid = "linear-gradient(0deg, black 1px, transparent 0) 0 0 / 4px 4px #a79cee"
                    full = capture(page, grid)
                    for name, (x, y, right, bottom) in regions:
                        for offset in range(4):
                            clip = dict(x=x, y=y - offset, width=right - x, height=bottom - y + offset)
                            patch = Image.open(BytesIO(page.screenshot(clip=clip))).convert("RGB")
                            expected = full.crop((x, y - offset, right, bottom))
                            self.assertLessEqual(peak(ImageChops.difference(expected, patch)), 14, name)
                    editor = page.locator("[contenteditable]")
                    editor.click()
                    for text in ("draft", "", "x"):
                        editor.fill(text)
                        frame = Image.open(BytesIO(page.screenshot())).convert("RGB")
                        stable = ImageChops.difference(full, frame).crop((80, 10, 370, 70))
                        self.assertLessEqual(peak(stable), 2)
                    editor.fill("")
                    editor.blur()
                    page.evaluate("""() => {
                        document.documentElement.style.setProperty('--glass-opacity', '100%')
                        document.documentElement.style.setProperty('--glass-backdrop-filter', 'none')
                    }""")
                    solid = ImageChops.difference(capture(page, "red"), capture(page, "lime"))
                    for name, box in regions:
                        self.assertGreater(peak(scene.crop(box)), 50, name)
                        self.assertLessEqual(peak(detail.crop(box)), 5, name)
                        self.assertLessEqual(peak(solid.crop(box)), 2, name)
            browser.close()
