"""
qa_reel.py - Automated Pre-Flight & Render QA Gate for AI Video Studio.
Verifies audio loudness/peak/sample-rate, duration parity with edit_plan.json,
unintended black frames, and builds a 4x2 contact sheet across all scenes.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from audio_engine import analyze_audio, probe_media_info

STUDIO = Path(__file__).resolve().parent.parent


def detect_black_segments(video_path: Path) -> list[dict[str, float]]:
    res = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(video_path),
            "-vf", "blackdetect=d=0.15:pix_th=0.08", "-an", "-f", "null", "-",
        ],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    out: list[dict[str, float]] = []
    for line in res.stderr.splitlines():
        m = re.search(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", line)
        if m:
            out.append({
                "start": round(float(m.group(1)), 3),
                "end": round(float(m.group(2)), 3),
                "duration": round(float(m.group(3)), 3),
            })
    return out


def build_contact_sheet(video_path: Path, edit_plan: dict[str, Any], out_jpg: Path) -> Path:
    scenes = edit_plan["scenes"]

    def _scene_ts(idx: int, frac: float) -> float:
        sc = scenes[min(idx, len(scenes) - 1)]
        s0 = float(sc["startSec"])
        dur = max(0.2, float(sc["endSec"]) - s0)
        return round(min(float(edit_plan["totalSec"]) - 0.15, s0 + dur * frac), 2)

    timestamps = [
        _scene_ts(0, 0.42),
        _scene_ts(1, 0.55),
        _scene_ts(2, 0.35),
        _scene_ts(2, 0.92),
        _scene_ts(3, 0.65),
        _scene_ts(4, 0.50),
        _scene_ts(5, 0.45),
        round(max(0.1, float(edit_plan["totalSec"]) - 0.8), 2),
    ]
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        thumbs: list[Image.Image] = []
        for idx, ts in enumerate(timestamps):
            img_p = Path(tmp) / f"f_{idx}.jpg"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-ss", str(ts),
                    "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(img_p),
                ],
                check=True,
            )
            with Image.open(img_p) as im:
                thumbs.append(im.resize((360, 640), Image.Resampling.LANCZOS).copy())

        sheet = Image.new("RGB", (360 * 4, 640 * 2), (20, 17, 15))
        for i, im in enumerate(thumbs):
            col = i % 4
            row = i // 4
            sheet.paste(im, (col * 360, row * 640))
        sheet.save(out_jpg, quality=92)
    return out_jpg


def detect_frozen_and_pops(video_path: Path) -> dict[str, Any]:
    """Scan low-res decoded frames for unintentional frozen spans (>=12f) and unplanned pop spikes."""
    w, h = 180, 320
    res = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(video_path),
            "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
    )
    if res.returncode != 0 or not res.stdout:
        return {"frozen_spans": [], "held_pct": 0.0, "pop_frames": []}
    n_bytes = w * h * 3
    n = len(res.stdout) // n_bytes
    if n < 3:
        return {"frozen_spans": [], "held_pct": 0.0, "pop_frames": []}
    frames = np.frombuffer(res.stdout[: n * n_bytes], np.uint8).reshape(n, h, w, 3)
    diff = np.abs(np.diff(frames.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
    frozen: list[list[int]] = []
    run_start: int | None = None
    for i, d in enumerate(diff):
        if d < 0.02:
            run_start = i if run_start is None else run_start
        else:
            if run_start is not None and i - run_start >= 12:
                frozen.append([int(run_start), int(i)])
            run_start = None
    if run_start is not None and len(diff) - run_start >= 12:
        frozen.append([int(run_start), int(len(diff))])
    med = np.array([np.median(diff[max(0, i - 8) : i + 9]) for i in range(len(diff))])
    pops = [int(i + 1) for i in range(len(diff)) if diff[i] > 3.5 * med[i] + 3.0]
    return {
        "frozen_spans": frozen,
        "held_pct": round(float((diff < 0.3).mean() * 100.0), 1),
        "pop_frames": pops[:40],
    }


def run_qa(video_path: Path, edit_plan_path: Path, out_dir: Path) -> dict[str, Any]:
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    edit_plan = json.loads(edit_plan_path.read_text(encoding="utf-8"))

    info = probe_media_info(video_path)
    audio_rep = analyze_audio(video_path)
    blacks = detect_black_segments(video_path)
    motion_stats = detect_frozen_and_pops(video_path)
    sheet_path = build_contact_sheet(video_path, edit_plan, out_dir / "qa_contact_sheet.jpg")

    dur_diff = abs(info["duration_sec"] - float(edit_plan["totalSec"]))
    lufs = audio_rep.integrated_lufs
    peak = audio_rep.true_peak_db

    checks = {
        "duration_parity_ok": dur_diff <= 0.25,
        "sample_rate_48k_ok": info["sample_rate"] == 48000,
        "lufs_broadcast_ok": lufs is not None and (-15.2 <= lufs <= -12.8),
        "true_peak_safe_ok": peak is not None and peak <= -0.8,
        "no_accidental_dead_black_ok": len(blacks) == 0,
        "no_long_frozen_spans_ok": len(motion_stats["frozen_spans"]) == 0,
    }

    report = {
        "video": str(video_path),
        "passed": all(checks.values()),
        "checks": checks,
        "metrics": {
            "duration_sec": info["duration_sec"],
            "expected_sec": edit_plan["totalSec"],
            "duration_diff_sec": round(dur_diff, 4),
            "sample_rate": info["sample_rate"],
            "channels": info["channels"],
            "integrated_lufs": lufs,
            "true_peak_db": peak,
            "black_segments": blacks,
            "frozen_spans": motion_stats["frozen_spans"],
            "held_frame_pct": motion_stats["held_pct"],
            "pop_frames_count": len(motion_stats["pop_frames"]),
            "contact_sheet": str(sheet_path),
        },
        "audio_report": asdict(audio_rep),
    }

    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    vid = Path(sys.argv[1]) if len(sys.argv) > 1 else STUDIO / "out" / "pillow_height_reel_v3.mp4"
    plan = Path(sys.argv[2]) if len(sys.argv) > 2 else STUDIO / "src" / "projects" / "pillow_height" / "edit_plan.json"
    out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else STUDIO / "out"
    rep = run_qa(vid, plan, out_dir)
    print(json.dumps({"passed": rep["passed"], "checks": rep["checks"], "metrics": rep["metrics"]}, indent=2))
    sys.exit(0 if rep["passed"] else 1)
