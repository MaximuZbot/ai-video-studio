"""
lut_pack.py - Generate standard 33x33x33 .cube 3D LUT files for FFmpeg lut3d (Lumetri-style grading).
Run: python studio_engine/lut_pack.py
"""
from pathlib import Path
import numpy as np

LUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "luts"


def _clamp(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr, 0.0, 1.0)


def _s_curve(x: np.ndarray, strength: float = 0.15) -> np.ndarray:
    return _clamp(x + strength * np.sin(2.0 * np.pi * x) * (-1.0) * 0.5)


def _build_lut(title: str, transform_fn, size: int = 33) -> str:
    grid = np.linspace(0.0, 1.0, size)
    # .cube order: R varies fastest, then G, then B
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    out = _clamp(transform_fn(rgb))

    lines = [
        f'TITLE "{title}"',
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for row in out:
        lines.append(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}")
    return "\n".join(lines) + "\n"


def _warm_editorial(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    r2 = r * 1.03 + 0.015 * (1.0 - luma)
    g2 = g * 1.01 + 0.005 * (1.0 - luma)
    b2 = b * 0.95 - 0.01 * luma
    out = np.stack([r2, g2, b2], axis=-1)
    return _s_curve(out, 0.10)


def _clean_commercial(rgb: np.ndarray) -> np.ndarray:
    luma = 0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2]
    sat = rgb + 0.12 * (rgb - luma[:, None])
    return _s_curve(sat * 1.02, 0.12)


def _teal_orange(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shadows = 1.0 - luma
    highlights = luma
    r2 = r + 0.07 * highlights - 0.04 * shadows
    g2 = g + 0.01 * shadows
    b2 = b + 0.08 * shadows - 0.05 * highlights
    return _s_curve(np.stack([r2, g2, b2], axis=-1), 0.16)


def _moody_doc(rgb: np.ndarray) -> np.ndarray:
    luma = 0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2]
    desat = rgb * 0.85 + luma[:, None] * 0.15
    lifted = desat * 0.92 + 0.03
    return _s_curve(lifted, 0.18)


def _vintage_paper(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    r2 = r * 1.04 + 0.025
    g2 = g * 1.01 + 0.018
    b2 = b * 0.91 + 0.015
    return _s_curve(np.stack([r2, g2, b2], axis=-1), 0.08)


PRESETS = {
    "warm_editorial": ("Warm Editorial Film", _warm_editorial),
    "clean_commercial": ("Clean Commercial Crisp", _clean_commercial),
    "teal_orange": ("Teal and Orange Cinema", _teal_orange),
    "moody_doc": ("Moody Documentary", _moody_doc),
    "vintage_paper": ("Vintage Paper Warmth", _vintage_paper),
}


def generate_all() -> list[Path]:
    LUT_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for key, (title, fn) in PRESETS.items():
        path = LUT_DIR / f"{key}.cube"
        path.write_text(_build_lut(title, fn), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    paths = generate_all()
    print(f"Generated {len(paths)} .cube LUTs in {LUT_DIR}")
