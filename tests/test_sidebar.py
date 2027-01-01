import json
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APPEARANCES = tuple((theme, mode) for theme in ("nyx", "nyx-plus", "nyxmas") for mode in ("dark", "light"))


def sidebar_pixels(page):
    png = page.screenshot(clip={"x": 0, "y": 0, "width": 256, "height": 868})
    return Image.open(BytesIO(png)).convert("RGB")


def render_sidebar(page, css, mode, left):
    page.set_content(f"""
        <!doctype html>
        <html class="{mode}" style="--glass-opacity: 40%">
        <style>{css}</style>
        <div data-slot="sidebar-container" style="position:fixed; inset:0 auto 0 {left}px; width:256px">
            <div data-slot="sidebar-inner" style="height:100%"></div>
        </div>
    """)
    return sidebar_pixels(page)


class SidebarTest(unittest.TestCase):
    def test_sky_survives_reopening_mid_slide(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 1512, "height": 868}, device_scale_factor=2)
            for theme, mode in APPEARANCES:
                with self.subTest(theme=theme, mode=mode):
                    css = json.loads((ROOT / f"{theme}.json").read_text())["css"]
                    opened = render_sidebar(page, css, mode, 0)
                    brightness = ImageStat.Stat(opened.convert("L")).mean[0]
                    if mode == "light":
                        self.assertGreater(brightness, 180)
                    else:
                        self.assertLess(brightness, 100)
                    self.assertIsNone(opened.getcolors(maxcolors=1), "The sidebar is a solid color")

                    render_sidebar(page, css, mode, -128)
                    page.locator('[data-slot="sidebar-container"]').evaluate("el => el.style.left = '0px'")
                    reopened = sidebar_pixels(page)
                    self.assertIsNone(ImageChops.difference(opened, reopened).getbbox())
            browser.close()
