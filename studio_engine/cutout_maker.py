"""
cutout_maker.py - Convert generated studio images into tight organic torn-paper
editorial cutouts with subtle paper grain and soft drop shadow.
"""
from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

PAPER_WHITE = (251, 247, 239)


def add_paper_grain(rgb_arr: np.ndarray, strength: float = 3.5, seed: int = 1) -> np.ndarray:
    rng = np.random.RandomState(seed)
    noise = rng.normal(0, strength, rgb_arr.shape)
    return np.clip(rgb_arr.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def segment_subject_solid(
    img_path: Path,
    bg_diff_thresh: float = 16.0,
    grad_thresh: float = 12.0,
    use_grabcut: bool = True,
    min_area_frac: float = 0.012,
) -> tuple[Image.Image, np.ndarray]:
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    border_pixels = np.concatenate([
        rgb[:8, :, :].reshape(-1, 3),
        rgb[-8:, :, :].reshape(-1, 3),
        rgb[:, :8, :].reshape(-1, 3),
        rgb[:, -8:, :].reshape(-1, 3),
    ], axis=0)
    bg_color = np.median(border_pixels, axis=0)
    diff = np.linalg.norm(rgb.astype(np.float32) - bg_color.astype(np.float32), axis=2)

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gray_blur = cv2.GaussianBlur(gray, (5, 5), 0)
    gx = cv2.Sobel(gray_blur, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray_blur, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt(gx ** 2 + gy ** 2)

    edge_barrier = (grad > grad_thresh).astype(np.uint8)
    edge_barrier = cv2.dilate(edge_barrier, np.ones((3, 3), np.uint8), iterations=1)
    is_bg_candidate = (diff < bg_diff_thresh) & (edge_barrier == 0)

    labeled, _ = ndimage.label(is_bg_candidate)
    border_labels = set()
    border_labels.update(np.unique(labeled[0, :]))
    border_labels.update(np.unique(labeled[-1, :]))
    border_labels.update(np.unique(labeled[:, 0]))
    border_labels.update(np.unique(labeled[:, -1]))
    border_labels.discard(0)

    bg_mask = np.isin(labeled, list(border_labels))
    fg_mask = ~bg_mask

    if use_grabcut:
        gc_mask = np.full((h, w), cv2.GC_PR_FGD, dtype=np.uint8)
        gc_mask[bg_mask] = cv2.GC_PR_BGD
        gc_mask[bg_mask & (diff < bg_diff_thresh * 0.75)] = cv2.GC_BGD
        eroded_fg = cv2.erode(fg_mask.astype(np.uint8), np.ones((15, 15), np.uint8), iterations=1) > 0
        definite_fg = eroded_fg & (diff > 28)
        gc_mask[definite_fg] = cv2.GC_FGD
        try:
            cv2.grabCut(bgr, gc_mask, None, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64), 3, cv2.GC_INIT_WITH_MASK)
            fg_mask = ((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD)) | definite_fg
        except Exception:
            pass

    fg_mask = ndimage.binary_fill_holes(fg_mask)
    fg_lbl, n_comp = ndimage.label(fg_mask)
    if n_comp > 0:
        sizes = ndimage.sum(fg_mask, fg_lbl, range(1, n_comp + 1))
        min_area = h * w * min_area_frac
        keep = [i + 1 for i, s in enumerate(sizes) if s >= min_area]
        if not keep:
            keep = [int(np.argmax(sizes)) + 1]
        fg_mask = np.isin(fg_lbl, keep)

    fg_u8 = cv2.GaussianBlur(fg_mask.astype(np.uint8) * 255, (5, 5), 1.0)
    return Image.fromarray(rgb), fg_u8


def build_torn_paper_cutout(
    rgb_img: Image.Image,
    alpha_u8: np.ndarray,
    border_px: int = 20,
    torn_amp: int = 6,
    paper_color: tuple[int, int, int] = PAPER_WHITE,
    seed: int = 7,
    pad: int = 44,
) -> Image.Image:
    w, h = rgb_img.size
    canvas_w, canvas_h = w + pad * 2, h + pad * 2

    padded_rgb = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    subj_rgba = rgb_img.convert("RGBA")
    subj_rgba.putalpha(Image.fromarray(alpha_u8))
    padded_rgb.paste(subj_rgba, (pad, pad))

    padded_alpha = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    padded_alpha[pad:pad + h, pad:pad + w] = alpha_u8
    fg_bin = (padded_alpha > 128).astype(np.uint8)

    ksize = border_px * 2 + 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    _ = cv2.dilate(fg_bin, kernel, iterations=1)

    dist_out = cv2.distanceTransform(1 - fg_bin, cv2.DIST_L2, 5)
    rng = np.random.RandomState(seed)
    low_noise = cv2.resize(rng.uniform(-1, 1, (canvas_h // 24 + 2, canvas_w // 24 + 2)).astype(np.float32), (canvas_w, canvas_h), interpolation=cv2.INTER_CUBIC)
    mid_noise = cv2.resize(rng.uniform(-1, 1, (canvas_h // 8 + 2, canvas_w // 8 + 2)).astype(np.float32), (canvas_w, canvas_h), interpolation=cv2.INTER_LINEAR)
    hi_noise = cv2.resize(rng.uniform(-1, 1, (canvas_h // 3 + 2, canvas_w // 3 + 2)).astype(np.float32), (canvas_w, canvas_h), interpolation=cv2.INTER_LINEAR)
    wobble = low_noise * (torn_amp * 0.9) + mid_noise * (torn_amp * 0.6) + hi_noise * (torn_amp * 0.35)

    paper_mask_bin = np.maximum((dist_out <= (border_px + wobble)).astype(np.uint8), fg_bin)
    paper_mask_bin = ndimage.binary_fill_holes(paper_mask_bin).astype(np.uint8)
    paper_alpha = cv2.GaussianBlur(paper_mask_bin * 255, (3, 3), 0.7)

    paper_arr = add_paper_grain(np.full((canvas_h, canvas_w, 3), paper_color, dtype=np.uint8), strength=3.5, seed=seed + 100)
    paper_img = Image.fromarray(np.dstack([paper_arr, paper_alpha]), "RGBA")

    shadow_alpha = (cv2.GaussianBlur(paper_alpha, (21, 21), 6.0).astype(np.float32) * 0.25).astype(np.uint8)
    shadow_rgba = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)
    shadow_rgba[:, :, :3] = (46, 30, 22)
    shadow_rgba[:, :, 3] = shadow_alpha
    shadow_shifted = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    shadow_shifted.paste(Image.fromarray(shadow_rgba, "RGBA"), (6, 8))

    out = Image.alpha_composite(shadow_shifted, paper_img)
    out = Image.alpha_composite(out, padded_rgb)

    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def segment_subject_tight(
    img_path: Path,
    bg_diff_thresh: float = 36.0,
    grad_thresh: float = 14.0,
    open_px: int = 9,
    min_area_frac: float = 0.02,
) -> tuple[Image.Image, np.ndarray]:
    """Floodfill background & soft studio floor shadows up to true object seam edges."""
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    # Sample top-left & top-right pure studio corners (usually free of floor cast shadows)
    corners = np.concatenate([
        rgb[:16, :16, :].reshape(-1, 3),
        rgb[:16, -16:, :].reshape(-1, 3),
        rgb[:8, :, :].reshape(-1, 3),
    ], axis=0)
    bg_color = np.median(corners, axis=0)
    diff = np.linalg.norm(rgb.astype(np.float32) - bg_color.astype(np.float32), axis=2)

    # Stronger blur so soft floor cast-shadow gradients vanish while pillow seams stay sharp
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gray_blur = cv2.GaussianBlur(gray, (9, 9), 0)
    gx = cv2.Sobel(gray_blur, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray_blur, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt(gx ** 2 + gy ** 2)

    edge_barrier = (grad > grad_thresh).astype(np.uint8)
    edge_barrier = cv2.dilate(edge_barrier, np.ones((3, 3), np.uint8), iterations=1)

    # Low-chroma shadow floor pixels also melt away even if slightly darker than pure white
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1].astype(np.float32)
    val = hsv[:, :, 2].astype(np.float32)
    is_neutral_floor = (sat < 26) & (val > 195) & (edge_barrier == 0)

    is_bg_candidate = ((diff < bg_diff_thresh) | is_neutral_floor) & (edge_barrier == 0)

    labeled, _ = ndimage.label(is_bg_candidate)
    border_labels = set()
    border_labels.update(np.unique(labeled[0, :]))
    border_labels.update(np.unique(labeled[-1, :]))
    border_labels.update(np.unique(labeled[:, 0]))
    border_labels.update(np.unique(labeled[:, -1]))
    border_labels.discard(0)

    fg_mask = ~np.isin(labeled, list(border_labels))
    fg_mask = ndimage.binary_fill_holes(fg_mask)

    # Morphological opening strips thin floor-shadow tails without eating the solid pillow
    if open_px > 0:
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_px * 2 + 1, open_px * 2 + 1))
        fg_mask = cv2.morphologyEx(fg_mask.astype(np.uint8), cv2.MORPH_OPEN, ker) > 0
        fg_mask = ndimage.binary_fill_holes(fg_mask)

    fg_lbl, n_comp = ndimage.label(fg_mask)
    if n_comp > 0:
        sizes = ndimage.sum(fg_mask, fg_lbl, range(1, n_comp + 1))
        min_area = h * w * min_area_frac
        keep = [i + 1 for i, s in enumerate(sizes) if s >= min_area]
        if not keep:
            keep = [int(np.argmax(sizes)) + 1]
        fg_mask = np.isin(fg_lbl, keep)

    fg_u8 = cv2.GaussianBlur(fg_mask.astype(np.uint8) * 255, (5, 5), 1.0)
    return Image.fromarray(rgb), fg_u8


def segment_pillow_studio(img_path: Path, bg_tol: float = 20.0, grad_thresh: float = 8.0) -> tuple[Image.Image, np.ndarray]:
    """Segment white/cream pillows tightly using corner backdrop field + GrabCut floor-shadow removal."""
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    # Bilinear studio backdrop model interpolated from corners
    tl = np.median(rgb[:24, :24].reshape(-1, 3), axis=0)
    tr = np.median(rgb[:24, -24:].reshape(-1, 3), axis=0)
    bl = np.median(rgb[-24:, :24].reshape(-1, 3), axis=0)
    br = np.median(rgb[-24:, -24:].reshape(-1, 3), axis=0)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    bg_field = tl * (1 - xx) * (1 - yy) + tr * xx * (1 - yy) + bl * (1 - xx) * yy + br * xx * yy
    diff = np.linalg.norm(rgb.astype(np.float32) - bg_field, axis=2)

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gray_blur = cv2.GaussianBlur(gray, (5, 5), 0)
    gx = cv2.Sobel(gray_blur, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray_blur, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt(gx ** 2 + gy ** 2)

    # Seed definite background around outer borders & flat studio regions, definite foreground in pillow core
    gc_mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)
    edge_hit = (grad > grad_thresh) | (diff > bg_tol)
    # Pillow core bounding box (rough central mass)
    core_mask = np.zeros((h, w), dtype=bool)
    core_mask[int(h * 0.28):int(h * 0.72), int(w * 0.20):int(w * 0.80)] = True
    # Only promote textured/shaded/colored pixels near center to probable/definite foreground
    gc_mask[core_mask & ((grad > 3.5) | (diff > 10.0))] = cv2.GC_PR_FGD
    gc_mask[core_mask & (diff > 22.0)] = cv2.GC_FGD
    gc_mask[~edge_hit & (diff < 12.0)] = cv2.GC_BGD
    gc_mask[:int(h * 0.08), :] = cv2.GC_BGD
    gc_mask[-int(h * 0.08):, :] = cv2.GC_BGD
    gc_mask[:, :int(w * 0.05)] = cv2.GC_BGD
    gc_mask[:, -int(w * 0.05):] = cv2.GC_BGD

    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, gc_mask, None, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_MASK)

    fg_mask = (gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
    fg_mask = cv2.morphologyEx(fg_mask.astype(np.uint8), cv2.MORPH_CLOSE, ker) > 0
    fg_mask = ndimage.binary_fill_holes(fg_mask)

    open_ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    fg_mask = cv2.morphologyEx(fg_mask.astype(np.uint8), cv2.MORPH_OPEN, open_ker) > 0
    fg_lbl, n_comp = ndimage.label(fg_mask)
    if n_comp > 0:
        sizes = ndimage.sum(fg_mask, fg_lbl, range(1, n_comp + 1))
        fg_mask = fg_lbl == (int(np.argmax(sizes)) + 1)

    fg_u8 = cv2.GaussianBlur(fg_mask.astype(np.uint8) * 255, (5, 5), 1.0)
    return Image.fromarray(rgb), fg_u8


def warm_shift_cyan_pixels(rgb_img: Image.Image) -> Image.Image:
    """Shift cool cyan/blue sweat droplets inside illustrations toward warm beige-cream."""
    arr = np.array(rgb_img, dtype=np.uint8)
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    is_cyan = (h >= 78) & (h <= 125) & (s > 35)
    hsv[:, :, 0] = np.where(is_cyan, 18.0, h)
    hsv[:, :, 1] = np.where(is_cyan, s * 0.42, s)
    hsv[:, :, 2] = np.where(is_cyan, np.minimum(248.0, v * 1.06), v)
    warm_rgb = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
    return Image.fromarray(warm_rgb)


def build_cutout_file(
    input_path: Path,
    output_path: Path,
    mode: str = "tight",
    border_px: int = 18,
    torn_amp: int = 5,
    seed: int = 11,
) -> Path:
    """Process a single input image into a torn-paper RGBA cutout PNG."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if mode == "pillow":
        rgb, alpha = segment_pillow_studio(input_path)
    elif mode == "solid":
        rgb, alpha = segment_subject_solid(input_path)
    else:
        rgb, alpha = segment_subject_tight(input_path)
    cut = build_torn_paper_cutout(rgb, alpha, border_px=border_px, torn_amp=torn_amp, seed=seed)
    cut.save(output_path, optimize=True)
    return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Convert a studio image into an organic torn-paper PNG cutout.")
    parser.add_argument("--input", required=True, type=Path, help="Input image path")
    parser.add_argument("--output", required=True, type=Path, help="Output PNG path")
    parser.add_argument("--mode", choices=["tight", "pillow", "solid"], default="tight")
    parser.add_argument("--border-px", type=int, default=18)
    parser.add_argument("--torn-amp", type=int, default=5)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()

    out = build_cutout_file(
        args.input,
        args.output,
        mode=args.mode,
        border_px=args.border_px,
        torn_amp=args.torn_amp,
        seed=args.seed,
    )
    print(f"Saved cutout: {out}")
