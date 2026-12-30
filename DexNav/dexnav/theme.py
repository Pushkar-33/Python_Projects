"""Colours and fonts for the dark DexNav theme."""

BG = "#0a0817"
SIDEBAR = "#0e0b1f"
CARD = "#15112b"
CARD_HI = "#1d1840"
BORDER = "#2b2360"
BORDER_HI = "#5b43c9"

ACCENT = "#8b5cf6"
ACCENT_HI = "#a78bfa"
ACCENT_DIM = "#4c3a99"
CYAN = "#22d3ee"

TEXT = "#f4f2ff"
MUTED = "#a29dcb"
DIM = "#6e69a0"

GOOD = "#34d399"
BAD = "#f87171"
WARN = "#fbbf24"
IMMUNE = "#38bdf8"
NEUTRAL = "#cbd5e1"

FONT_FAMILY = "Segoe UI"


def font(size: int = 10, weight: str = "normal"):
    return (FONT_FAMILY, size, weight)


def _rgb(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(r, g, b) -> str:
    return "#%02x%02x%02x" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def blend(c1: str, c2: str, t: float) -> str:
    """Mix c1 -> c2; t=0 gives c1, t=1 gives c2."""
    a, b = _rgb(c1), _rgb(c2)
    return _hex(*(a[i] * (1 - t) + b[i] * t for i in range(3)))


def shade(c: str, factor: float) -> str:
    """factor < 1 darkens, > 1 lightens."""
    r, g, b = _rgb(c)
    return _hex(r * factor, g * factor, b * factor)
