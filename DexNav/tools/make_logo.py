"""
Builds assets/logo.png and assets/dexnav.ico from tools/logo_source.jpg.

The source is an app-icon mock-up on a blurred home-screen background, so the icon itself
(a rounded square, measured at x 205-819, y 204-818 with corner radius ~134 px) is cropped out
and everything outside the rounded corners is made transparent.
"""
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"

BOX = (205, 204, 819, 818)      # icon bounds in the 1024x1024 source
RADIUS = 134
INSET = 2                       # trim the soft outer edge


def build() -> Image.Image:
    src = Image.open(HERE / "logo_source.jpg").convert("RGBA")
    icon = src.crop(BOX)
    w, h = icon.size
    s = 4                                                     # supersample the mask for clean corners
    mask = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (INSET * s, INSET * s, (w - INSET) * s - 1, (h - INSET) * s - 1), radius=(RADIUS - INSET) * s, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    icon.putalpha(mask)
    side = max(w, h)
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(icon, ((side - w) // 2, (side - h) // 2), icon)
    return out


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    big = build()
    big.resize((256, 256), Image.LANCZOS).save(ASSETS / "logo.png")
    big.resize((256, 256), Image.LANCZOS).save(
        ASSETS / "dexnav.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("logo + icon written from", HERE / "logo_source.jpg")
