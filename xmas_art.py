import base64
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image

from art import BAYER_8, SUPERSAMPLE, hex_rgb, lerp

SKY_W, SKY_H = 400, 225

RED, RED_DARK, RED_LIGHT = "#d6405c", "#a82c47", "#f39aa9"
PINE, PINE_DARK = "#3f7f6a", "#2e6355"
GOLD, GOLD_LIGHT, GOLD_DARK = "#e2b24a", "#f4d78c", "#b4842c"
INK, BARK, WHITE, FUR = "#3f3cb4", "#8a5a44", "#ffffff", "#dde3f5"

BASE = [(0.0, "#d9def7"), (0.55, "#e9ecfb"), (1.0, "#f4f6fd")]
STOPS = [(-1.8, "#e6e6fa"), (-1.0, "#c9c3fa"), (-0.35, "#b4aaff"), (0.1, "#8ea3ff"),
         (0.6, "#a2b2f6"), (1.1, "#b39aee"), (1.7, "#dca8e2"), (2.4, "#ebe2f6")]
PALETTE = np.stack([hex_rgb(c) for c in (
    "#f4f6fd", "#eceefb", "#e2e6fa", "#d9def7", "#cfd2f6", "#c9c3fa", "#b4aaff",
    "#8ea3ff", "#a2b2f6", "#b39aee", "#9c8ef0", "#dca8e2", "#ebe2f6", "#ffffff")])

FLAKES = (["c"], [".e.", "ece", ".e."], ["e.c.e", ".ece.", "ccccc", ".ece.", "e.c.e"])

HAT = [
    "........rrrrr........",
    "......rrrrrrrrr......",
    ".....rrrrrrrrrrrr....",
    "....rrrrrrrrrrrrRr...",
    "....rrrrrrrrrrrr.RR..",
    "...rrrrrrrrrrrrR..Rr.",
    "...rrrrrrrrrrrrR...ww",
    "..rrrrrrrrrrrrrR..www",
    "..rrrrrrrrrrrrrR..wwW",
    ".wwwwwwwwwwwwwwww.WW.",
    "wwWwwWwwWwwWwwWwwW...",
    ".WWWWWWWWWWWWWWWW....",
]
HAT_COLORS = {"r": RED, "R": RED_DARK, "w": WHITE, "W": FUR}

SNOWMAN = [
    "....kkk....",
    "...kkkkk...",
    "..KKKKKKK..",
    "...wwwww...",
    "..wwkwkwW..",
    "..wwwooww..",
    "...wwwwW...",
    "..rrrrrrr..",
    "....wwrRw..",
    ".wwwwwrwwW.",
    "wwwwkwwwwwW",
    "wwwwwwwwwwW",
    ".wwwkwwwwW.",
    "..WWWWWWW..",
]
SNOWMAN_COLORS = {"k": "#2b2d4a", "K": RED, "w": WHITE, "W": "#cfd7f1", "o": "#f08a3c", "r": RED, "R": RED_DARK}

SLEIGH = [
    "....rr......",
    "...rrwR.....",
    "...wffw.....",
    "r..rrrr.....",
    "rr.rrrrrrrr.",
    "rrrrrrrrrrr.",
    ".rrrrrrrrr..",
    "g.........g.",
    ".gggggggggg.",
]
DEER_TOP = [
    "..........a.a",
    ".........a.a.",
    "..........aa.",
    ".........aaab",
    "..a......aa..",
    ".aaaaaaaaaa..",
    "..AAAAAAAA...",
]
DEER_LEGS = (
    [".a......a....", "a........a..."],
    ["..a.....a....", "..a.....a...."],
    ["..aa...aa....", "............."],
    ["...a...a.a...", "....a........"],
)
DEER_BOB = (0, 0, -1, 0)
SLEIGH_COLORS = {"r": RED, "R": RED_DARK, "w": WHITE, "f": "#f4c7a8", "g": GOLD, "a": INK, "A": "#6466d6", "b": GOLD, "l": GOLD_DARK, "s": GOLD_LIGHT}
SLEIGH_FRAME_W, SLEIGH_FRAME_H = 50, 11

LIGHT_BULBS = ((6, RED), (19, GOLD), (31, "#4fae84"), (44, "#7f97ff"))
LIGHTS_W, LIGHTS_H = 50, 8
CAP_H = 5


@dataclass(frozen=True)
class Sprite:
    x: int
    y: int
    w: int
    h: int


def ramp(stops, t):
    out = np.zeros(t.shape + (3,)) + hex_rgb(stops[0][1])
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        inside = ((t >= t0) & (t < t1))[..., None]
        out = np.where(inside, lerp(hex_rgb(c0), hex_rgb(c1), (t - t0) / (t1 - t0)), out)
    return np.where((t >= stops[-1][0])[..., None], hex_rgb(stops[-1][1]), out)


def nyx_band(u, v):
    center = 0.78 - u * 0.72 + 0.035 * np.sin(u * 9.0) + 0.02 * np.sin(u * 23 + 1)
    width = 0.11 + 0.05 * np.sin(u * 5 + 0.7)
    d = (v - center) / width
    band = np.exp(-d * d * 0.9) * np.clip(u * 2.2, 0, 1) * np.clip((1.05 - u) * 4, 0, 1)
    return center, d, band


def paint():
    ys, xs = np.mgrid[0:SKY_H * SUPERSAMPLE, 0:SKY_W * SUPERSAMPLE]
    u = (xs + 0.5) / (SKY_W * SUPERSAMPLE)
    v = (ys + 0.5) / (SKY_H * SUPERSAMPLE)
    img = ramp(BASE, v)
    img = lerp(img, hex_rgb("#e4e2fa"), np.exp(-(((u - 0.62) / 0.5) ** 2 + ((v - 0.45) / 0.55) ** 2)) * 0.7)
    center, d, band = nyx_band(u, v)
    streak = 0.75 + 0.25 * np.sin(u * 60 + v * 22) * np.sin(u * 17 + 2)
    img = lerp(img, ramp(STOPS, d), band * streak * 1.15)
    curtain = np.exp(-((v - (center + 0.18)) / 0.25) ** 2) * (0.5 + 0.5 * np.sin(u * 140 + np.sin(u * 13) * 3)) ** 3
    img = lerp(img, hex_rgb("#b39aee"), curtain * band.clip(0.15, 1) * 0.45)
    shape = (SKY_H, SUPERSAMPLE, SKY_W, SUPERSAMPLE)
    return img.reshape(*shape, 3).mean(axis=(1, 3)), band.reshape(shape).mean(axis=(1, 3))


class Canvas:
    def __init__(self, pixels):
        self.px = pixels
        self.h, self.w = pixels.shape[:2]

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            rgba = [*hex_rgb(color[:7]), int(color[7:9] or "ff", 16)]
            self.px[y, x] = rgba[:self.px.shape[2]]

    def draw(self, rows, x0, y0, colors, outline=None):
        cells = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch != "."}
        if outline:
            for (x, y) in cells:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if (x + dx, y + dy) not in cells:
                        self.set(x0 + x + dx, y0 + y + dy, outline)
        for (x, y), ch in cells.items():
            self.set(x0 + x, y0 + y, colors[ch])


def sky_scene(rng):
    img, band = paint()
    threshold = np.tile(BAYER_8, (SKY_H // 8 + 1, SKY_W // 8 + 1))[:SKY_H, :SKY_W]
    jittered = img + threshold[..., None] * 16
    out = PALETTE[((jittered[:, :, None, :] - PALETTE[None, None]) ** 2).sum(-1).argmin(-1)]
    c = Canvas(out)
    quiet = band < 0.25

    stars = quiet & (rng.random((SKY_H, SKY_W)) < 0.0014)
    for y, x in zip(*np.nonzero(stars)):
        c.set(x, y, (GOLD, GOLD_DARK, "#9c8ef0")[rng.integers(3)])
    placed = 0
    while placed < 10:
        y, x = int(rng.integers(3, int(SKY_H * 0.6))), int(rng.integers(3, SKY_W - 3))
        if quiet[y, x]:
            c.set(x, y, GOLD)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.set(x + dx, y + dy, GOLD_LIGHT)
            placed += 1

    for _ in range(30):
        t = rng.random()
        shape = FLAKES[0 if t < 0.55 else 1 if t < 0.88 else 2]
        x0, y0 = int(rng.integers(2, SKY_W - 6)), int(rng.integers(2, int(SKY_H * 0.78)))
        c.draw(shape, x0, y0, {"c": WHITE, "e": "#eef1fd"}, "#c3ccf2" if len(shape) == 5 else None)

    nx, ny = int(SKY_W * 0.9), int(SKY_H * 0.1)
    for i in range(-3, 4):
        c.set(nx + i, ny, GOLD if abs(i) < 2 else GOLD_LIGHT)
        c.set(nx, ny + i, GOLD if abs(i) < 2 else GOLD_LIGHT)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        c.set(nx + dx, ny + dy, GOLD_LIGHT)

    xs = np.arange(SKY_W)
    far = SKY_H * 0.885 - 5.5 * np.sin(xs / 34 + 1.3) - 2.4 * np.sin(xs / 14)
    near = SKY_H * 0.95 - 5 * np.sin(xs / 48 + 4) - 1.8 * np.sin(xs / 11 + 2)

    def drift(top, fill, shade, rim):
        for x in xs:
            y0 = int(round(top[x]))
            for y in range(max(y0, 0), SKY_H):
                depth = y - y0
                c.set(x, y, shade if depth < 6 and BAYER_8[y % 8, x % 8] + 0.5 > depth / 6 else fill)
            c.set(x, y0 - 1, rim)

    drift(far, "#eef1fc", "#dde3f8", "#c3ccf2")
    for x, h, star in ((88, 15, False), (100, 10, False), (265, 13, False), (281, 21, True),
                       (297, 12, False), (372, 15, False), (386, 9, False)):
        tree(c, x, int(round(far[x])) + 1, h, rng, star)
    drift(near, WHITE, "#ebeffc", "#b8c3f0")
    for x, body, ribbon, lift in ((328, RED, GOLD, 5), (337, PINE, RED, 4), (160, INK, GOLD, 4)):
        gift(c, x, int(round(near[x])) - lift, body, ribbon)
    return out


def tree(c, bx, by, h, rng, star):
    tier_rows = -(-h // 3)
    for r in range(h):
        t, k = divmod(r, tier_rows)
        half = round(0.6 + t * 1.4 + k * 0.95)
        y = by - 2 - h + r
        for dx in range(-half, half + 1):
            edge = k == 0 or abs(dx) == half
            color = PINE if dx < 0 else PINE_DARK
            if (k == 0 and t > 0) or (edge and dx <= 0 and rng.random() < 0.55):
                color = WHITE
            elif rng.random() < 0.09:
                color = (RED, GOLD, "#7f97ff")[rng.integers(3)]
            c.set(bx + dx, y, color)
    c.set(bx, by - 2, BARK)
    c.set(bx, by - 1, BARK)
    if star:
        y = by - 3 - h
        for dx, dy, col in ((0, 0, GOLD), (-1, 0, GOLD_LIGHT), (1, 0, GOLD_LIGHT), (0, -1, GOLD_LIGHT)):
            c.set(bx + dx, y + dy, col)


def gift(c, x0, y0, body, ribbon):
    for y in range(5):
        for x in range(6):
            c.set(x0 + x, y0 + y, ribbon if x == 2 or y == 1 else RED_DARK if x > 3 and body == RED else body)
    c.set(x0 + 1, y0 - 1, ribbon)
    c.set(x0 + 3, y0 - 1, ribbon)


def sleigh_frame(i):
    grid = [["."] * SLEIGH_FRAME_W for _ in range(SLEIGH_FRAME_H)]

    def paste(rows, x0, y0):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != "." and 0 <= y0 + y < SLEIGH_FRAME_H:
                    grid[y0 + y][x0 + x] = ch

    sleigh_y = 2 if i % 2 else 1
    paste(SLEIGH, 6, sleigh_y)
    for n, x0 in enumerate((21, 36)):
        f = (i + n * 2) % 4
        paste(DEER_TOP + DEER_LEGS[f], x0, 1 + DEER_BOB[f])
    for x in range(17, 23):
        grid[5 + sleigh_y // 2][x] = "l"
    for x in range(32, 37):
        grid[5][x] = "l"
    for k, (tx, ty) in enumerate(((4, 7), (2, 5), (0, 8), (3, 9))):
        if (k + i) % 4 < 2:
            grid[ty][tx] = "s"
    return ["".join(r) for r in grid]


def lights_tiles():
    sag = [round(3.2 * np.sin(np.pi * (x % 25) / 25)) for x in range(LIGHTS_W)]
    blank = lambda: [["."] * LIGHTS_W for _ in range(LIGHTS_H)]
    base, glow_a, glow_b = blank(), blank(), blank()
    colors = {"w": "#3f6b5c", "c": "#6f6c80"}
    for x in range(LIGHTS_W):
        base[sag[x]][x] = "w"
    for i, (x, col) in enumerate(LIGHT_BULBS):
        y, bulb, halo = sag[x] + 1, "ABCD"[i], "abcd"[i]
        colors[bulb], colors[halo] = col, col + "70"
        base[y][x] = base[y][x + 1] = "c"
        for dx, dy in ((0, 1), (1, 1), (0, 2), (1, 2)):
            base[y + dy][x + dx] = bulb
        glow = glow_b if i % 2 else glow_a
        for dx, dy in ((-1, 1), (2, 1), (-1, 2), (2, 2), (0, 3), (1, 3)):
            if y + dy < LIGHTS_H:
                glow[y + dy][x + dx] = halo
    return [["".join(r) * (SKY_W // LIGHTS_W) for r in g] for g in (base, glow_a, glow_b)], colors


def snow_cap(rng):
    rows = [["."] * SKY_W for _ in range(CAP_H)]
    for x in range(SKY_W):
        h = int(max(1, min(4, round(2 + 1.1 * np.sin(x * 0.33) + 0.7 * np.sin(x * 1.07 + 1) + rng.random() - 0.5))))
        for y in range(CAP_H - h, CAP_H):
            rows[y][x] = "e" if y == CAP_H - 1 else "c"
        rows[CAP_H - h][x] = "c"
    return ["".join(r) for r in rows]


def build():
    rng = np.random.default_rng(12)
    strip_h = 48
    sheet = np.zeros((strip_h + SKY_H, SKY_W, 4))
    c = Canvas(sheet)
    sprites = {}

    def place(name, rows, x, y, colors, outline=None):
        pad = 1 if outline else 0
        c.draw(rows, x + pad, y + pad, colors, outline)
        sprites[name] = Sprite(x, y, len(rows[0]) + pad * 2, len(rows) + pad * 2)

    place("hat", HAT, 0, 0, HAT_COLORS, "#c7a9b8")
    place("snowman", SNOWMAN, 24, 0, SNOWMAN_COLORS, "#aeb9e4")
    for i in range(4):
        c.draw(sleigh_frame(i), 38 + i * SLEIGH_FRAME_W, 0, SLEIGH_COLORS)
    sprites["sleigh"] = Sprite(38, 0, SLEIGH_FRAME_W, SLEIGH_FRAME_H)
    tiles, light_colors = lights_tiles()
    for i, (name, rows) in enumerate(zip(("lights", "glow-a", "glow-b"), tiles)):
        place(name, rows, 0, 16 + i * LIGHTS_H, light_colors)
    place("cap", snow_cap(rng), 0, 40, {"c": WHITE, "e": "#e6ebfa"})
    sheet[strip_h:, :, :3] = sky_scene(rng)
    sheet[strip_h:, :, 3] = 255
    buffer = io.BytesIO()
    Image.fromarray(sheet.astype(np.uint8), "RGBA").save(buffer, "WEBP", lossless=True, quality=100, method=6, exact=True)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode(), sprites, sheet.shape[1], sheet.shape[0]


if __name__ == "__main__":
    url, sprites, w, h = build()
    print(len(url), w, h, sprites)
