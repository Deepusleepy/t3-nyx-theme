import base64
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SUPERSAMPLE = 3


GLASS_BLUR, GLASS_SATURATION = 2.9, 1.1
BLUR_SHRINK = 5
BLEND_STEPS = 3
VIVIDNESS = 1.12


@dataclass(frozen=True)
class Sky:
    width: int
    height: int
    seed: int
    blend_reach: int = 75
    dither_strength: int = 16


PALETTE_HEX = [
    "#000000", "#0b0b26", "#15174a", "#22246e", "#302f94", "#3f3cb4",
    "#4f5bd6", "#6f8cff", "#8a7fe8", "#b4aaff", "#5a35a0", "#7d45c2",
    "#a552c8", "#d06cc6", "#2a1d5c", "#eef0ff",
]

BAYER_8 = np.array([
    [0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
    [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
    [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
    [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21],
]) / 64 - 0.5


def hex_rgb(value: str) -> np.ndarray:
    return np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)], float)


def lerp(a, b, t):
    t = np.clip(t, 0, 1)
    return a + (b - a) * (t[..., None] if np.ndim(t) else t)


def blended_palette(colors, reach: float) -> np.ndarray:
    base = [hex_rgb(c) for c in colors]
    blends = [
        lerp(a, b, step / BLEND_STEPS)
        for i, a in enumerate(base) for b in base[i + 1:]
        if np.linalg.norm(a - b) < reach
        for step in range(1, BLEND_STEPS)
    ]
    return np.unique(np.round(np.array(base + blends)), axis=0)


def dithered(img: np.ndarray, palette: np.ndarray, strength: float) -> np.ndarray:
    height, width = img.shape[:2]
    threshold = np.tile(BAYER_8, (height // 8 + 1, width // 8 + 1))[:height, :width]
    gray = img.mean(-1, keepdims=True)
    jittered = gray + (img - gray) * VIVIDNESS + threshold[..., None] * strength
    nearest = [((row[:, None, :] - palette[None]) ** 2).sum(-1).argmin(-1) for row in jittered]
    return palette[np.stack(nearest)]


DAY_PALETTE = [
    "#f9f9ff", "#f2f1fe", "#e9e7fc", "#dfddff", "#d2ccff", "#bdafff",
    "#9587f4", "#778afa", "#a1b6ff", "#badfff", "#cca1ee", "#e8afe3",
    "#ffd6d2", "#fff1de", "#fffbf5", "#ffffff",
]


def paint_sky(sky: Sky, daylight: bool = False) -> np.ndarray:
    ys, xs = np.mgrid[0:sky.height * SUPERSAMPLE, 0:sky.width * SUPERSAMPLE]
    u = (xs + 0.5) / (sky.width * SUPERSAMPLE)
    v = (ys + 0.5) / (sky.height * SUPERSAMPLE)

    glow = np.exp(-(((u - 0.62) / 0.5) ** 2 + ((v - 0.45) / 0.55) ** 2))
    if daylight:
        img = lerp(hex_rgb("#d9e5ff"), hex_rgb("#fff5f1"), v)
        img = lerp(img, hex_rgb("#ebe3ff"), glow * 0.75)
    else:
        img = hex_rgb("#0b0b26") * glow[..., None] * 0.9

    center = 0.78 - u * 0.72 + 0.035 * np.sin(u * 9.0) + 0.02 * np.sin(u * 23 + 1)
    width = 0.11 + 0.05 * np.sin(u * 5 + 0.7)
    d = (v - center) / width
    band = np.exp(-d * d * 0.9) * np.clip(u * 2.2, 0, 1) * np.clip((1.05 - u) * 4, 0, 1)

    stops = [(-1.8, "#2a1d5c"), (-1.0, "#8a7fe8"), (-0.35, "#b4aaff"), (0.1, "#6f8cff"),
             (0.6, "#4f5bd6"), (1.1, "#7d45c2"), (1.7, "#d06cc6"), (2.4, "#5a35a0")]
    if daylight:
        stops = [(-1.8, "#eae4fc"), (-1.0, "#c1adff"), (-0.35, "#9685ff"), (0.1, "#7693fd"),
                 (0.6, "#a6caff"), (1.1, "#e2b3f3"), (1.7, "#ffd4d0"), (2.4, "#fff0db")]
    color = np.zeros_like(img) + hex_rgb(stops[0][1])
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        inside = ((d >= d0) & (d < d1))[..., None]
        color = np.where(inside, lerp(hex_rgb(c0), hex_rgb(c1), (d - d0) / (d1 - d0)), color)
    color = np.where((d >= stops[-1][0])[..., None], hex_rgb(stops[-1][1]), color)

    streak = 0.75 + 0.25 * np.sin(u * 60 + v * 22) * np.sin(u * 17 + 2)
    img = lerp(img, color, band * streak * 1.15)

    curtain = np.exp(-((v - (center + 0.18)) / 0.25) ** 2) * (0.5 + 0.5 * np.sin(u * 140 + np.sin(u * 13) * 3)) ** 3
    img = lerp(img, hex_rgb("#aa86ee" if daylight else "#7d45c2"), curtain * band.clip(0.15, 1) * 0.45)

    return img.reshape(sky.height, SUPERSAMPLE, sky.width, SUPERSAMPLE, 3).mean(axis=(1, 3))


def add_stars(pixels: np.ndarray, dark: np.ndarray, seed: int) -> None:
    height, width = dark.shape
    rng = np.random.default_rng(seed)
    colors = np.stack([hex_rgb(h) for h in PALETTE_HEX])
    speck = dark & (rng.random((height, width)) < 0.009)
    pixels[speck] = colors[rng.choice([1, 2, 3, 14], size=speck.sum())]
    stars = dark & (rng.random((height, width)) < 0.0022)
    pixels[stars] = colors[rng.choice([8, 9, 15], size=stars.sum())]
    for _ in range(10):
        y, x = rng.integers(3, int(height * 0.6)), rng.integers(3, width - 3)
        if dark[y, x]:
            pixels[y, x] = colors[15]
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                pixels[y + dy, x + dx] = colors[9]


def webp_url(image: Image.Image, **options) -> str:
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", method=6, **options)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode()


def blurred_url(pixels: np.ndarray) -> str:
    sky = Image.fromarray(pixels.astype(np.uint8), "RGB")
    soft = ImageEnhance.Color(sky.filter(ImageFilter.GaussianBlur(GLASS_BLUR))).enhance(GLASS_SATURATION)
    return webp_url(soft.resize((sky.width // BLUR_SHRINK, sky.height // BLUR_SHRINK), Image.Resampling.BOX), quality=90)


def encode_sky(pixels: np.ndarray) -> tuple[str, str]:
    image = Image.fromarray(pixels.astype(np.uint8), "RGB")
    return webp_url(image, lossless=True, quality=100, exact=True), blurred_url(pixels)


def build_art_urls(sky: Sky) -> tuple[str, str]:
    painted = paint_sky(sky)
    pixels = dithered(painted, blended_palette(PALETTE_HEX, sky.blend_reach), sky.dither_strength)
    add_stars(pixels, dark=painted.sum(-1) < 40, seed=sky.seed)
    return encode_sky(pixels)


def morning_clouds(pixels: np.ndarray, rng: np.random.Generator) -> None:
    height, width = pixels.shape[:2]
    y = np.arange(height)[:, None]
    x = np.arange(width)
    for base, scale, shade, light in (
        (0.90, 0.65, "#e1d5fc", "#fff3d9"),
        (0.97, 0.85, "#cbd5ff", "#f9efff"),
        (1.07, 1.10, "#e6e8ff", "#fffaff"),
    ):
        edge = np.full(width, height, dtype=float)
        center = 0
        while center < width + 50:
            radius = rng.uniform(10, 32) * scale
            offset = (center / width - 0.68) * 3
            level = height * (base - 0.15 * min(offset ** 2, 1)) + rng.uniform(-6, 6)
            for dx, dy, size in ((0, 0, 1), (-0.84, -0.24, 0.51), (0.94, -0.22, 0.48)):
                distance = (x - center) / radius - dx
                cap = np.sqrt(np.maximum(0, size ** 2 - distance ** 2))
                edge = np.minimum(edge, np.where(cap > 0, level + radius * (dy - cap), height))
            center += int(radius * rng.uniform(1, 1.5))
        slope = x * 1.5
        left = np.minimum.accumulate(edge - slope) + slope
        right = np.minimum.accumulate((edge + slope)[::-1])[::-1] - slope
        depth = y - np.minimum(left, right)
        pixels[depth >= 0] = hex_rgb(shade)
        pixels[(depth >= 0) & (depth < 2)] = hex_rgb(light)
        pixels[(depth >= 2) & (depth < 5)] = lerp(hex_rgb(light), hex_rgb(shade), 0.6)


def daylight_urls(sky: Sky) -> tuple[str, str]:
    painted = paint_sky(sky, daylight=True)
    pixels = dithered(painted, blended_palette(DAY_PALETTE, sky.blend_reach), sky.dither_strength)
    rng = np.random.default_rng(sky.seed)
    height, width = pixels.shape[:2]
    quiet = painted.mean(axis=2) > 211
    stars = quiet & (rng.random((height, width)) < 0.0016)
    pixels[stars] = rng.choice([hex_rgb(c) for c in ("#8276d8", "#a2a3f5", "#ffffff")], size=stars.sum())
    for _ in range(30):
        y, x = rng.integers(2, height - 2), rng.integers(2, width - 2)
        if quiet[y, x]:
            pixels[y - 1:y + 2, x] = pixels[y, x - 1:x + 2] = hex_rgb(rng.choice(["#a18deb", "#f3ad62"]))
            pixels[y, x] = 255
    morning_clouds(pixels, rng)
    return encode_sky(pixels)
