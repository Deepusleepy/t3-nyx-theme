import json
import re
import sys
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Callable

import xmas_art
from art import Sky, build_art_urls, daylight_urls

ROOT = Path(__file__).parent
CSS_LIMIT = 100_000


@dataclass(frozen=True)
class Art:
    url: str
    width: int
    sprites: dict = field(default_factory=dict)
    blur_url: str = ""


@cache
def nyx_skies() -> tuple[Art, Art]:
    sky = Sky(480, 270, seed=7)
    night, night_blur = build_art_urls(sky)
    day, day_blur = daylight_urls(Sky(sky.width, sky.height, sky.seed, blend_reach=38, dither_strength=13))
    return Art(night, sky.width, blur_url=night_blur), Art(day, sky.width, blur_url=day_blur)


def xmas_sheet(scene: xmas_art.Scene) -> Callable[[], Art]:
    def build_sheet() -> Art:
        url, sprites, width, blur_url = xmas_art.build(scene)
        return Art(url, width, sprites, blur_url)

    return build_sheet


DARK_COLORS = {
    "canvas": "#000000",
    "chrome": "#000000",
    "toolbar": "#000000",
    "sidebar": "#000000",
    "sidebarBorder": "#16161d",
    "border": "#1f1f27",
    "accent": "#8a7fe8",
    "accentForeground": "#06061a",
    "focus": "#8a7fe8",
    "surface": "#0d0c20",
    "surfaceRaised": "#110f2a",
    "surfaceOverlay": "#0c0b1c",
    "input": "#24224a",
    "messageSurface": "#1e1b48",
    "messageAction": "#7f78e6",
    "messageActionForeground": "#ffffff",
    "messageActionHover": "#948df0",
    "update": "#8a7fe8",
    "updateForeground": "#b4aaff",
    "updateSurface": "#17152e",
    "warningSurface": "#0b0a1ee6",
    "errorSurface": "#0b0a1ee6",
    "muted": "#1a1840",
    "secondary": "#16143a",
    "secondaryForeground": "#f1f0ff",
    "mutedForeground": "#a6a3c0",
    "secondaryLabel": "#a6a3c0",
    "sidebarMutedForeground": "#9d9ab8",
    "sidebarControlSurface": "#000000",
    "codeBackground": "#08071a",
    "terminalBackground": "#000000",
    "terminalCursor": "#b4aaff",
    "terminalSelection": "#2a2660",
}


LIGHT_COLORS = {
    "canvas": "#eef1fc",
    "chrome": "#eef1fc",
    "toolbar": "#eef1fc",
    "toolbarForeground": "#1a1c33",
    "toolbarBorder": "#dfe4f6",
    "toolbarControl": "#ffffff",
    "toolbarControlForeground": "#1a1c33",
    "toolbarControlHover": "#f3f5fd",
    "sidebar": "#eef1fc",
    "sidebarForeground": "#1a1c33",
    "sidebarMutedForeground": "#66698a",
    "sidebarControlSurface": "#ffffff00",
    "sidebarBorder": "#dfe4f6",
    "text": "#1a1c33",
    "textMuted": "#66698a",
    "border": "#dfe3f5",
    "input": "#d3d8ef",
    "accent": "#4f5bd6",
    "accentForeground": "#ffffff",
    "focus": "#4f5bd6",
    "surface": "#ffffff",
    "surfaceRaised": "#fbfcff",
    "surfaceOverlay": "#ffffff",
    "secondary": "#f3f5fd",
    "secondaryForeground": "#1a1c33",
    "muted": "#f3f5fd",
    "mutedForeground": "#66698a",
    "placeholder": "#6c7093",
    "secondaryLabel": "#66698a",
    "iconMuted": "#7a7d9c",
    "messageSurface": "#e9ecfb",
    "messageForeground": "#1a1c33",
    "messageAction": "#4f5bd6",
    "messageActionForeground": "#ffffff",
    "messageActionHover": "#5f6be0",
    "update": "#4f5bd6",
    "updateForeground": "#3f3cb4",
    "updateSurface": "#e6e9fb",
    "accentSurface": "#6f7ee022",
    "accentSurfaceForeground": "#1a1c33",
    "codeBackground": "#ffffff",
    "codeForeground": "#1a1c33",
    "terminalBackground": "#ffffff",
    "terminalForeground": "#2a2640",
    "terminalCursor": "#d6405c",
    "terminalSelection": "#cfd6f5",
    "sidebarRowHover": "#4f5bd614",
    "sidebarRowActive": "#4f5bd61c",
    "sidebarRowSelected": "#4f5bd624",
}


DAY_COLORS = {
    **LIGHT_COLORS,
    "canvas": "#f4f4ff",
    "chrome": "#f4f4ff",
    "toolbar": "#f4f4ff",
    "sidebar": "#f4f4ff",
    "text": "#211e40",
    "textMuted": "#555372",
    "mutedForeground": "#575574",
    "secondaryLabel": "#575574",
    "sidebarMutedForeground": "#565372",
    "placeholder": "#606080",
    "accent": "#594dc4",
    "focus": "#594dc4",
    "messageAction": "#594dc4",
    "messageActionHover": "#4537ae",
    "terminalCursor": "#594dc4",
    "input": "#dddafa",
}


EVE_COLORS = {
    **DARK_COLORS,
    "sidebarControlSurface": "#00000000",
    "accentSurface": "#8a7fe824",
    "accentSurfaceForeground": "#f1f0ff",
    "sidebarRowHover": "#b4aaff14",
    "sidebarRowActive": "#b4aaff1f",
    "sidebarRowSelected": "#8a7fe829",
}


@dataclass(frozen=True)
class Half:
    source: str
    scene: xmas_art.Scene
    colors: dict


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    sources: tuple[str, ...]
    plus_pressed: str = ""


@dataclass(frozen=True)
class PairedTheme:
    id: str
    name: str
    shared: str
    light: Half
    dark: Half


THEMES = (
    Theme("nyx", "Nyx", ("theme.css",)),
    Theme(
        "nyx-plus",
        "Nyx Plus",
        ("theme.css", "plus.css"),
        plus_pressed=",[data-model-picker-sidebar] [aria-pressed=true]",
    ),
    PairedTheme(
        "nyxmas",
        "Nyxmas",
        "xmas.css",
        light=Half("nyxmas.css", xmas_art.DAY, LIGHT_COLORS),
        dark=Half("eve.css", xmas_art.EVE, EVE_COLORS),
    ),
)


SHORT_VARIABLES = {
    "--nyx-key-glow": "--kg",
    "--nyx-key-rim": "--kr",
    "--nyx-key": "--k",
    "--nyx-art-width": "--w",
    "--nyx-sheen-edge": "--s",
    "--nyx-grid": "--g",
    "--nyx-dot": "--d",
    "--nyx-art": "--a",
    "--nyx-sky": "--b",
    "--nyx-shine": "--h",
    "--nyx-cane": "--c",
    "--nyx-cap": "--p",
    "--nyx-haze": "--hz",
    "--nyx-sheen": "--sn",
    "--nyx-side": "--sd",
    "--nyx-opacity": "--op",
    "--nyx-glass": "--ngl",
    "--nyx-blur": "--bl",
}


def minify(css: str) -> str:
    strings: list[str] = []

    def stash(match: re.Match) -> str:
        strings.append(match.group(0))
        return f"\x00{len(strings) - 1}\x00"

    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r'="([A-Za-z_][\w-]*)"\]', r"=\1]", css)
    css = re.sub(r'"[^"]*"|url\(data:[^)]*\)', stash, css)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    css = re.sub(r":\s+", ":", css)
    css = re.sub(r"\s*!important", "!important", css)
    css = re.sub(r" ([*/]) ", r"\1", css)
    css = css.replace(";}", "}")
    css = re.sub(r"\btransparent\b", "#0000", css)
    css = re.sub(r"#([0-9a-f])\1([0-9a-f])\2([0-9a-f])\3(([0-9a-f])\5)?\b", lambda m: "#" + m.group(1) + m.group(2) + m.group(3) + (m.group(5) or ""), css, flags=re.I)
    css = re.sub(r"\s*([<>])\s*", r"\1", css)
    css = re.sub(r"(?<![\w.])0\.(\d)", r".\1", css)
    for long_name in sorted(SHORT_VARIABLES, key=len, reverse=True):
        css = css.replace(long_name, SHORT_VARIABLES[long_name])
    long_names = sorted(set(re.findall(r"--nyx-[\w-]+", css)), key=lambda name: (-len(name), name))
    if len(long_names) > 26:
        sys.exit(f"{len(long_names)} --nyx-* variables need short names; add the extras to SHORT_VARIABLES")
    for i, long_name in enumerate(long_names):
        css = css.replace(long_name, f"--n{chr(97 + i)}")
    css = re.sub(r"(?<=[{};,])&(?: |(?=>))", "", css)
    css = re.sub(r"\bnyx-(wiggle|fly|fall|hop|jingle)\b", lambda m: "k" + m.group(1)[0] + m.group(1)[-1], css)
    css = re.sub(r"\x00(\d+)\x00", lambda m: strings[int(m.group(1))], css)
    return css.strip()


def place_sprites(css: str, art: Art) -> str:
    def number(value: float, unit: str) -> str:
        return f"{round(value, 4):g}{unit}" if value else "0"

    def replace(match: re.Match) -> str:
        kind, name, scale, unit = match.group(1), match.group(2), float(match.group(3)), match.group(4)
        sprite = art.sprites[name]
        if kind == "S":
            return f"var(--a) {number(-sprite.x * scale, unit)} {number(-sprite.y * scale, unit)}/{number(art.width * scale, unit)} auto"
        return number({"W": sprite.w, "H": sprite.h}[kind] * scale, unit)

    return re.sub(r"__([SWH]):([\w-]+):([\d.]+)(px|em)__", replace, css)


def checked(theme: "Theme | PairedTheme", css: str) -> str:
    if len(css) > CSS_LIMIT:
        sys.exit(f"{theme.id} css is {len(css)} characters; the limit is {CSS_LIMIT}")
    if "__" in re.sub(r"url\(data:[^)]*\)", "", css):
        sys.exit(f"{theme.id} css has an unexpanded placeholder")
    return css


def build_nyx(theme: Theme) -> dict:
    night, day = nyx_skies()
    styles = [(ROOT / source).read_text() for source in ("glass.css", *theme.sources)]
    styles.append(":where(html:not(.dark)) {\n" + (ROOT / "day.css").read_text() + "\n}")
    css = minify("\n".join(styles))
    css = css.replace("__PLUS_PRESSED__", theme.plus_pressed).replace("__ART_WIDTH__", str(night.width))
    css = css.replace("__ART__", night.url).replace("__BLUR__", night.blur_url)
    css = css.replace("__DAY__", day.url).replace("__DAY_BLUR__", day.blur_url)
    return {
        "version": 1,
        "name": theme.name,
        "appearance": "dark",
        "colors": DARK_COLORS,
        "variants": {"light": DAY_COLORS},
        "css": checked(theme, css),
    }


def scoped(selector: str, half: Half, name: str) -> str:
    rules = (ROOT / half.source).read_text().replace(":root {", "& {", 1)
    return f"{selector} {{\n& {{ --nyx-art: url(__ART_{name}__); --nyx-blur: url(__BLUR_{name}__); --nyx-gallop: url(__GALLOP_{name}__); }}\n{rules}\n}}"


def build_paired(theme: PairedTheme) -> dict:
    light, dark = xmas_sheet(theme.light.scene)(), xmas_sheet(theme.dark.scene)()
    if (light.sprites, light.width) != (dark.sprites, dark.width):
        sys.exit(f"{theme.id}: the light and dark art sheets must share one sprite layout")
    css = minify("\n".join((
        (ROOT / "glass.css").read_text(),
        (ROOT / theme.shared).read_text(),
        scoped(":where(html:not(.dark))", theme.light, "LIGHT"),
        scoped(":where(.dark)", theme.dark, "DARK"),
    )))
    css = place_sprites(css, light).replace("__ART_WIDTH__", str(light.width))
    for placeholder, url in {
        "__ART_LIGHT__": light.url,
        "__ART_DARK__": dark.url,
        "__BLUR_LIGHT__": light.blur_url,
        "__BLUR_DARK__": dark.blur_url,
        "__GALLOP_LIGHT__": xmas_art.galloping_sleigh(theme.light.scene),
        "__GALLOP_DARK__": xmas_art.galloping_sleigh(theme.dark.scene),
        "__TWINKLE__": xmas_art.twinkling_lights(),
    }.items():
        css = css.replace(placeholder, url)
    return {
        "version": 1,
        "name": theme.name,
        "appearance": "light",
        "colors": theme.light.colors,
        "variants": {"dark": theme.dark.colors},
        "css": checked(theme, css),
    }


def build(theme: Theme | PairedTheme) -> dict:
    return build_paired(theme) if isinstance(theme, PairedTheme) else build_nyx(theme)


if __name__ == "__main__":
    for theme in THEMES:
        built = build(theme)
        out = ROOT / f"{theme.id}.json"
        out.write_text(json.dumps(built, indent=2) + "\n")
        print(f"{out.name}: {len(built['css'])} css characters")
