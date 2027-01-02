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

    def test_grouped_titles_use_empty_badge_space(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page()
            for theme, mode in APPEARANCES:
                with self.subTest(theme=theme, mode=mode):
                    css = json.loads((ROOT / f"{theme}.json").read_text())["css"]
                    page.set_content(f"""
                        <!doctype html>
                        <html class="{mode}">
                        <style>
                            .line {{ display:flex; gap:10px; width:250px }}
                            .title {{ flex:1 }}
                            .slot {{ display:flex; margin-left:-10px }}
                            .slot > :not(:empty) {{ margin-left:10px }}
                            {css}
                        </style>
                        <div data-testid="sidebar-row-outline">
                            <div class="line">
                                <span class="title">Thread</span>
                                <span class="max-w-[40%]"></span>
                                <span class="slot"><span class="inset-y-0"><button>Snooze</button></span></span>
                            </div>
                        </div>
                    """)
                    page.locator(".line").hover()
                    details = page.locator(".title + span")
                    action = page.locator("button").bounding_box()
                    for content in ("", '<span class="flex-1"></span>'):
                        details.evaluate("(el, html) => el.innerHTML = html", content)
                        title = page.locator(".title").bounding_box()
                        self.assertEqual(title["x"] + title["width"], action["x"])
                    details.evaluate("el => el.textContent = 'Laptop'")
                    self.assertTrue(details.is_visible())
                    self.assertEqual(action, page.locator("button").bounding_box())
            browser.close()

    def test_captain_stack_only_paints_below_the_glass(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page()
            for theme, mode in APPEARANCES:
                with self.subTest(theme=theme, mode=mode):
                    css = json.loads((ROOT / f"{theme}.json").read_text())["css"]
                    page.set_content(f"""
                        <!doctype html>
                        <html class="{mode}">
                        <style>
                            :root {{ --primary: #8877ee }}
                            [data-thread-item] {{ position: relative; isolation: isolate;
                                width: 240px; padding-bottom: 12px; background: #49628a }}
                            .bg-sidebar {{ background-color: black }}
                            span {{ position: absolute; z-index: -1; height: 16px }}
                            [data-sidebar-row] {{ position: relative; height: 54px }}
                            {css}
                        </style>
                        <div data-thread-item class="isolate">
                            <span aria-hidden="true" class="bg-sidebar" style="inset: auto 14px 4px"></span>
                            <span aria-hidden="true" class="bg-sidebar" style="inset: auto 6px 8px"></span>
                            <div data-sidebar-row class="bg-sidebar" aria-current="page"></div>
                        </div>
                    """)
                    card = page.locator("[data-thread-item]")
                    stacked = Image.open(BytesIO(card.screenshot())).convert("RGB")
                    card.locator("span").evaluate_all("els => els.forEach(el => el.remove())")
                    plain = Image.open(BytesIO(card.screenshot())).convert("RGB")
                    delta = ImageChops.difference(stacked, plain)
                    self.assertIsNone(delta.crop((0, 0, 240, 54)).getbbox())
                    for y in (54, 58):
                        self.assertIsNotNone(delta.crop((0, y, 240, y + 4)).getbbox())
            browser.close()
