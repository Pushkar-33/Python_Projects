"""
One-off helper: cuts the 18 type glyphs out of the type-chart screenshot.

Each glyph is saved as a white-on-transparent PNG (assets/types/<type>.png) so the
app can tint/background it with any colour. Also prints the tile colours.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TYPES = ["normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
         "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark",
         "steel", "fairy"]

X0, PITCH, YC = 77.0, 38.33, 57      # header geometry in the screenshot
HALF = 15                            # half-size of the crop around each icon
OUT = 96                             # output glyph size


def main(src: str, dest: str) -> None:
    img = Image.open(src).convert("RGB")
    arr = np.asarray(img).astype(float)
    dest_dir = Path(dest)
    dest_dir.mkdir(parents=True, exist_ok=True)

    for i, name in enumerate(TYPES):
        xc = int(round(X0 + (i + 0.5) * PITCH))
        tile = arr[YC - HALF:YC + HALF, xc - HALF:xc + HALF]
        bg = np.median(np.concatenate([tile[:3].reshape(-1, 3), tile[-3:].reshape(-1, 3)]), axis=0)
        alpha = ((tile - bg) / (255.0 - bg + 1e-6)).mean(axis=2)
        alpha = np.clip(alpha * 1.15, 0, 1)

        a_img = Image.fromarray((alpha * 255).astype("uint8"), "L").resize((OUT, OUT), Image.LANCZOS)
        a = np.asarray(a_img).astype(float) / 255.0
        a = np.clip((a - 0.35) / 0.35, 0, 1)            # crisp up-scaled edges
        a = a * a * (3 - 2 * a)                         # smoothstep

        glyph = np.zeros((OUT, OUT, 4), dtype="uint8")
        glyph[..., :3] = 255
        glyph[..., 3] = (a * 255).astype("uint8")
        Image.fromarray(glyph, "RGBA").save(dest_dir / f"{name}.png")
        print(f"{name:9s} #{int(bg[0]):02x}{int(bg[1]):02x}{int(bg[2]):02x}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
