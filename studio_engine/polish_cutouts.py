"""
polish_cutouts.py - Clean compression blotches inside white-card Polaroid cutouts
while keeping the organic torn-edge alpha border crisp and clean.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image

ASSETS_DIR = Path(__file__).resolve().parent.parent / "public" / "projects" / "pillow_height" / "assets"

TARGET_CARDS = [
    "s3_man_too_high.png",
    "s3_man_too_low.png",
    "s4_side_sleeper.png",
    "s4_back_sleeper.png",
    "s4_stomach_sleeper.png",
    "s5_alignment.png",
    "s6_latex_pillow.png",
    "s6_cotton_pillow.png",
]


def clean_card_backdrop(path: Path) -> None:
    if not path.exists():
        return
    with Image.open(path) as im:
        rgba = np.array(im.convert("RGBA"), dtype=np.uint8)

    r, g, b, a = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2], rgba[:, :, 3]
    # Near-white studio backdrop pixels (low saturation, high brightness) inside opaque card
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = max_c - min_c
    is_backdrop = (a > 200) & (min_c >= 230) & (sat <= 16)

    # Set clean warm-white paper tone (#FAF8F3) to erase off-white JPEG blotches
    rgba[is_backdrop, 0] = 250
    rgba[is_backdrop, 1] = 248
    rgba[is_backdrop, 2] = 243

    Image.fromarray(rgba, mode="RGBA").save(path, optimize=True)


def main() -> None:
    for name in TARGET_CARDS:
        p = ASSETS_DIR / name
        clean_card_backdrop(p)
        print(f"Polished card backdrop: {name}")


if __name__ == "__main__":
    main()
