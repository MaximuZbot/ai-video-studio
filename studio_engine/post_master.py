"""
post_master.py - Apply real 33x33x33 .cube 3D LUT + organic temporal film grain
+ FastStart MP4 broadcast finishing via FFmpeg 8.
Usage: python studio_engine/post_master.py <input_mp4> <output_mp4> [--lut warm_editorial]
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
LUT_DIR = STUDIO / "assets" / "luts"


def apply_cube_master(
    input_mp4: Path,
    output_mp4: Path,
    lut_name: str = "warm_editorial",
    grain_strength: int = 3,
    crf: int = 18,
) -> Path:
    if not input_mp4.exists():
        raise FileNotFoundError(f"Input video not found: {input_mp4}")
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    vf_chain: list[str] = []
    if lut_name and lut_name != "none":
        lut_path = LUT_DIR / f"{lut_name}.cube"
        if not lut_path.exists():
            raise FileNotFoundError(f"LUT not found: {lut_path}")
        # Escape colons/backslashes for FFmpeg filtergraph on Windows
        escaped = str(lut_path).replace("\\", "/").replace(":", "\\:")
        vf_chain.append(f"lut3d=file='{escaped}':interp=tetrahedral")

    if grain_strength > 0:
        vf_chain.append(f"noise=alls={grain_strength}:allf=t+u")

    vf_chain.append("format=yuv420p")

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(input_mp4),
        "-vf", ",".join(vf_chain),
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(output_mp4),
    ]
    subprocess.run(cmd, check=True)
    return output_mp4


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_mp4", type=Path)
    parser.add_argument("output_mp4", type=Path)
    parser.add_argument("--lut", default="warm_editorial")
    parser.add_argument("--grain", type=int, default=3)
    args = parser.parse_args()

    out = apply_cube_master(args.input_mp4, args.output_mp4, lut_name=args.lut, grain_strength=args.grain)
    print(f"Mastered with LUT '{args.lut}': {out}")


if __name__ == "__main__":
    main()
