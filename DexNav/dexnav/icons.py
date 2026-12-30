"""Pillow-generated icons: type badges (from the chart glyphs) and sidebar icons."""
from __future__ import annotations

import math
from typing import Dict, Tuple

from PIL import Image, ImageDraw, ImageTk

from . import paths, theme
from .type_data import TYPE_COLORS

_glyphs: Dict[str, Image.Image] = {}
_photos: Dict[Tuple, ImageTk.PhotoImage] = {}


def _glyph(type_name: str) -> Image.Image:
    if type_name not in _glyphs:
        _glyphs[type_name] = Image.open(paths.asset("types", f"{type_name}.png")).convert("RGBA")
    return _glyphs[type_name]


def type_icon(type_name: str, size: int = 24, badge: bool = True) -> ImageTk.PhotoImage:
    """Round coloured badge with the white type glyph (badge=False -> glyph only)."""
    key = ("type", type_name, size, badge)
    if key in _photos:
        return _photos[key]
    s = 4
    big = size * s
    canvas = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    inset = 0
    if badge:
        color = TYPE_COLORS[type_name]
        d = ImageDraw.Draw(canvas)
        d.ellipse((0, 0, big - 1, big - 1), fill=color, outline=theme.shade(color, 0.72), width=s)
        inset = int(big * 0.2)
    g = _glyph(type_name).resize((big - 2 * inset, big - 2 * inset), Image.LANCZOS)
    canvas.alpha_composite(g, (inset, inset))
    img = canvas.resize((size, size), Image.LANCZOS)
    _photos[key] = ImageTk.PhotoImage(img)
    return _photos[key]


def pil_to_photo(img: Image.Image) -> ImageTk.PhotoImage:
    return ImageTk.PhotoImage(img)


def logo_photo(size: int) -> ImageTk.PhotoImage:
    key = ("logo", size)
    if key not in _photos:
        img = Image.open(paths.asset("logo.png")).convert("RGBA").resize((size, size), Image.LANCZOS)
        _photos[key] = ImageTk.PhotoImage(img)
    return _photos[key]


# ------------------------------------------------------------------ nav icons
def nav_icon(name: str, color: str, size: int = 22) -> ImageTk.PhotoImage:
    key = ("nav", name, color, size)
    if key in _photos:
        return _photos[key]
    S = 8
    N = 22.0
    k = size * S / N
    big = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    w = max(2, int(1.9 * k))

    def P(x, y):
        return (x * k, y * k)

    def seg(a, b):
        d.line([P(*a), P(*b)], fill=color, width=w)
        for x, y in (a, b):                                  # round caps
            d.ellipse([x * k - w / 2, y * k - w / 2, x * k + w / 2, y * k + w / 2], fill=color)

    def ring(x1, y1, x2, y2):
        d.ellipse([*P(x1, y1), *P(x2, y2)], outline=color, width=w)

    if name == "dashboard":
        for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
            d.rounded_rectangle([*P(x, y), *P(x + 7, y + 7)], radius=1.8 * k, outline=color, width=w)
    elif name == "gamedex":
        d.rounded_rectangle([*P(2, 6), *P(20, 17)], radius=5 * k, outline=color, width=w)
        seg((7, 9.5), (7, 13.5))
        seg((5, 11.5), (9, 11.5))
        for x, y in ((14.2, 10.2), (16.8, 12.8)):
            d.ellipse([*P(x - 1, y - 1), *P(x + 1, y + 1)], fill=color)
    elif name == "attack":
        seg((4, 4), (18, 18))
        seg((18, 4), (4, 18))
        seg((12.5, 16.5), (16.5, 12.5))
        seg((5.5, 12.5), (9.5, 16.5))
    elif name == "defense":
        pts = [(11, 2.5), (18.5, 5.5), (18.5, 11), (11, 19.5), (3.5, 11), (3.5, 5.5)]
        d.line([P(*p) for p in pts + [pts[0]]], fill=color, width=w, joint="curve")
    elif name == "chart":
        d.rounded_rectangle([*P(3, 3), *P(19, 19)], radius=2 * k, outline=color, width=w)
        seg((8.3, 3), (8.3, 19))
        seg((13.7, 3), (13.7, 19))
        seg((3, 8.3), (19, 8.3))
        seg((3, 13.7), (19, 13.7))
    elif name == "pokedex":
        ring(3.5, 3.5, 13.5, 13.5)
        seg((12, 12), (18.5, 18.5))
    elif name == "team":
        ring(7.5, 3.5, 14.5, 10.5)
        d.arc([*P(4, 12.5), *P(18, 26)], 180, 360, fill=color, width=w)
    elif name == "settings":
        ring(4.5, 4.5, 17.5, 17.5)
        ring(8.5, 8.5, 13.5, 13.5)
        for i in range(8):
            a = math.radians(i * 45)
            seg((11 + 6.5 * math.cos(a), 11 + 6.5 * math.sin(a)),
                (11 + 9.3 * math.cos(a), 11 + 9.3 * math.sin(a)))
    img = big.resize((size, size), Image.LANCZOS)
    _photos[key] = ImageTk.PhotoImage(img)
    return _photos[key]
