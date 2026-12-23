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


def paint_sky(sky: Sky) -> np.ndarray:
    ys, xs = np.mgrid[0:sky.height * SUPERSAMPLE, 0:sky.width * SUPERSAMPLE]
    u = (xs + 0.5) / (sky.width * SUPERSAMPLE)
    v = (ys + 0.5) / (sky.height * SUPERSAMPLE)

    glow = np.exp(-(((u - 0.62) / 0.5) ** 2 + ((v - 0.45) / 0.55) ** 2))
    img = hex_rgb("#0b0b26") * glow[..., None] * 0.9

    center = 0.78 - u * 0.72 + 0.035 * np.sin(u * 9.0) + 0.02 * np.sin(u * 23 + 1)
    width = 0.11 + 0.05 * np.sin(u * 5 + 0.7)
    d = (v - center) / width
    band = np.exp(-d * d * 0.9) * np.clip(u * 2.2, 0, 1) * np.clip((1.05 - u) * 4, 0, 1)

    stops = [(-1.8, "#2a1d5c"), (-1.0, "#8a7fe8"), (-0.35, "#b4aaff"), (0.1, "#6f8cff"),
             (0.6, "#4f5bd6"), (1.1, "#7d45c2"), (1.7, "#d06cc6"), (2.4, "#5a35a0")]
    color = np.zeros_like(img) + hex_rgb(stops[0][1])
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        inside = ((d >= d0) & (d < d1))[..., None]
        color = np.where(inside, lerp(hex_rgb(c0), hex_rgb(c1), (d - d0) / (d1 - d0)), color)
    color = np.where((d >= stops[-1][0])[..., None], hex_rgb(stops[-1][1]), color)

    streak = 0.75 + 0.25 * np.sin(u * 60 + v * 22) * np.sin(u * 17 + 2)
    img = lerp(img, color, band * streak * 1.15)

    curtain = np.exp(-((v - (center + 0.18)) / 0.25) ** 2) * (0.5 + 0.5 * np.sin(u * 140 + np.sin(u * 13) * 3)) ** 3
    img = lerp(img, hex_rgb("#7d45c2"), curtain * band.clip(0.15, 1) * 0.45)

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


def build_art_urls(sky: Sky) -> tuple[str, str]:
    painted = paint_sky(sky)
    pixels = dithered(painted, blended_palette(PALETTE_HEX, sky.blend_reach), sky.dither_strength)
    add_stars(pixels, dark=painted.sum(-1) < 40, seed=sky.seed)
    image = Image.fromarray(pixels.astype(np.uint8), "RGB")
    return webp_url(image, lossless=True, quality=100, exact=True), blurred_url(pixels)
