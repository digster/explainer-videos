"""The house look: color, type and light.

Deliberately small. It fixes what should feel the same across videos (type,
legibility, glow, banding-free backgrounds) and leaves composition and
illustration to each video. Colors are named for what they are, not what they
mean; a video assigns meaning ("the water is always SKY") and sticks to it.
"""

from __future__ import annotations

import logging

import manimpango
import numpy as np
from manim import ImageMobject, ManimColor, MathTypst, Text, VGroup, VMobject, config, tempconfig

from .project import FONTS

# Manim logs through `rich`; pydub and fontTools are chatty for no benefit here.
logging.getLogger("fontTools").setLevel(logging.WARNING)

# Darks: backgrounds and the shapes that sit on them.
INK = ManimColor("#0B1026")
NAVY = ManimColor("#16204A")
SLATE = ManimColor("#2C3A73")
# Lights: text and highlights. PAPER is warm so that pure white can mean "light".
PAPER = ManimColor("#F8F4E9")
MIST = ManimColor("#A9B6DE")
# Accents. All are readable on INK/NAVY and distinguishable from one another.
SUN = ManimColor("#FFC145")
CORAL = ManimColor("#FF6B5E")
ROSE = ManimColor("#FF8FB1")
LEAF = ManimColor("#7FD858")
TEAL = ManimColor("#2EC4B6")
SKY = ManimColor("#4DB5FF")
DEEP = ManimColor("#1B63C6")
VIOLET = ManimColor("#9B7BFF")

FONT = "Nunito"
for _file in FONTS.glob("*.ttf"):
    manimpango.register_font(str(_file))

# Burned-in captions live in the bottom strip of the frame (units of an 8-unit
# tall frame). Scenery may pass behind them; text and key action may not.
CAPTION_ZONE = 1.3


def label(text: str, size: float = 36, color=PAPER, weight: str = "SEMIBOLD", **kwargs) -> Text:
    """Text in the house font. Weights: NORMAL, SEMIBOLD, BOLD, ULTRABOLD."""
    # Pango snaps glyphs to whole pixels, which wrecks the kerning of small
    # text. Laying it out large and scaling down keeps the spacing even.
    #
    # Manim wraps text at the *output* width in pixels, so a line could break in
    # a draft and not in the final. Lift the limit: only "\n" breaks a line.
    with tempconfig({"pixel_width": 100_000}):
        mobject = Text(text, font=FONT, font_size=size * 4, color=color, weight=weight, **kwargs)
    return mobject.scale(0.25)


def math(expression: str, size: float = 56, color=PAPER, **kwargs) -> MathTypst:
    """An equation in Typst syntax: `math("e^(i pi) + 1 = 0")`.

    Wrap a part in `{{ part : name }}` to address it with `.select("name")`.
    """
    return MathTypst(expression, font_size=size, color=color, **kwargs)


def backdrop(*colors, light=None, light_at=(0.5, 0.3), reach=0.6) -> ImageMobject:
    """A full-frame gradient, top to bottom, optionally with a soft pool of light.

    `light_at` is (x, y) in fractions of the frame from the top left.
    """
    width, height = 1920, 1080
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    stops = np.stack([_rgb(color) for color in (colors or (NAVY, INK))])
    where = np.linspace(0, height - 1, len(stops))
    image = np.stack([np.interp(y, where, stops[:, c]) for c in range(3)], axis=-1)
    if light is not None:
        dx, dy = (x / width - light_at[0]) * 16 / 9, y / height - light_at[1]
        pool = np.exp(-(dx**2 + dy**2) / (2 * (reach / 2) ** 2))[..., None]
        image += (_rgb(light) - image) * pool * 0.55
    # Dark gradients have few 8-bit steps. Noise of about one step hides the bands.
    noise = np.random.default_rng(7).triangular(-1, 0, 1, (height, width, 1))
    pixels = np.clip(image * 255 + noise, 0, 255).round().astype(np.uint8)
    picture = ImageMobject(pixels)
    picture.height = config.frame_height
    picture.width = config.frame_width
    return picture.set_z_index(-100)


def glow(mobject: VMobject, color=None, spread: float = 26, strength: float = 0.5) -> VGroup:
    """A halo behind a shape: `VGroup(glow(sun), sun)`. Use on one thing at a time."""
    color = color or mobject.get_color()
    layers, count = VGroup(), 9
    for step in range(count, 0, -1):
        halo = mobject.copy().set_fill(opacity=0)
        # Overlapping translucent strokes add up to a smooth falloff.
        halo.set_stroke(color, width=spread * step / count * 2, opacity=strength / count)
        layers.add(halo)
    return layers


def _rgb(color) -> np.ndarray:
    return np.asarray(ManimColor(color).to_rgb(), dtype=np.float32)
