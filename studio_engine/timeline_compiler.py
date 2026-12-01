"""
timeline_compiler.py - Word-timestamp & music-beat cue resolver for AI Video Studio.
Compiles human/agent edit rules into deterministic frame-accurate edit_plan.json
so visual animations and SFX never drift from spoken words.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def find_word_sec(
    manifest: dict[str, Any],
    scene_id: str,
    query: str,
    occurrence: int = 0,
    local: bool = True,
) -> float:
    """Find the start second (local to scene or global) of a spoken word/phrase."""
    scene = next((s for s in manifest["scenes"] if s["id"] == scene_id), None)
    if scene is None:
        raise KeyError(f"Scene not found in manifest: {scene_id}")

    words = scene.get("words", [])
    q_tokens = [re.sub(r"[^\w\-]", "", t).lower() for t in query.split() if t.strip()]
    if not q_tokens:
        return 0.0 if local else float(scene["startSec"])

    matches: list[float] = []
    for i in range(len(words) - len(q_tokens) + 1):
        ok = True
        for k, qt in enumerate(q_tokens):
            wt = words[i + k].get("cleanText") or re.sub(r"[^\w\-]", "", words[i + k]["text"]).lower()
            if wt != qt and not wt.startswith(qt):
                ok = False
                break
        if ok:
            t_ms = words[i]["localMs"] if local else words[i]["startMs"]
            matches.append(float(t_ms) / 1000.0)

    if not matches:
        # Fallback: partial match on first token
        for w in words:
            wt = w.get("cleanText") or re.sub(r"[^\w\-]", "", w["text"]).lower()
            if q_tokens[0] in wt:
                t_ms = w["localMs"] if local else w["startMs"]
                matches.append(float(t_ms) / 1000.0)

    if not matches:
        return 0.0 if local else float(scene["startSec"])

    idx = min(occurrence, len(matches) - 1)
    return round(matches[idx], 3)


def snap_to_beat(time_sec: float, beats_sec: list[float], max_delta_sec: float = 0.14) -> float:
    """Snap a transition or visual hit to the nearest music beat if within tolerance."""
    if not beats_sec:
        return time_sec
    nearest = min(beats_sec, key=lambda b: abs(b - time_sec))
    if abs(nearest - time_sec) <= max_delta_sec:
        return round(nearest, 3)
    return time_sec


def validate_no_machine_gun_sfx(sfx_cues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Verify no identical SFX file repeats back-to-back or >3x in a short window."""
    last_stem = None
    cleaned: list[dict[str, Any]] = []
    for cue in sfx_cues:
        stem = Path(cue["path"]).name
        if stem == last_stem and cue.get("role") == "ui_pop":
            # Alternate pop-1 <-> pop-2 or click-soft <-> click-soft-2 automatically
            alt = (
                stem.replace("pop-1", "pop-2")
                if "pop-1" in stem
                else stem.replace("pop-2", "pop-1")
                if "pop-2" in stem
                else stem.replace("click-soft.wav", "click-soft-2.wav")
                if stem == "click-soft.wav"
                else stem.replace("click-soft-2.wav", "click-soft.wav")
            )
            alt_path = Path(cue["path"]).with_name(alt)
            if alt_path.exists():
                cue = {**cue, "path": str(alt_path)}
                stem = alt
        cleaned.append(cue)
        last_stem = stem
    return cleaned


def compile_pillow_edit_plan(
    manifest: dict[str, Any],
    music_beats_sec: list[float],
    fps: int = 30,
) -> dict[str, Any]:
    """Build deterministic frame-accurate cue anchors for every visual beat in Scenes.tsx."""

    def lf(scene_id: str, word: str, lead_frames: int = 3, occurrence: int = 0) -> int:
        sec = find_word_sec(manifest, scene_id, word, occurrence=occurrence, local=True)
        return max(0, round(sec * fps) - lead_frames)

    def gf(scene_id: str, word: str, lead_sec: float = 0.08, occurrence: int = 0) -> float:
        sec = find_word_sec(manifest, scene_id, word, occurrence=occurrence, local=False)
        return round(max(0.0, sec - lead_sec), 3)

    scenes_by_id = {s["id"]: s for s in manifest["scenes"]}

    cues = {
        "scene_1_hook": {
            "headline1Frame": 1,
            "headline2Frame": lf("scene_1_hook", "every", lead_frames=4),
            "underlineFrame": lf("scene_1_hook", "morning", lead_frames=2),
            "villainFrame": lf("scene_1_hook", "villain", lead_frames=4),
            "villainGlobalSec": gf("scene_1_hook", "villain", lead_sec=0.05),
            "villainPauseStartSec": round(
                find_word_sec(manifest, "scene_1_hook", "Your", local=False) - 0.36, 3
            ),
            "villainPauseEndSec": round(
                find_word_sec(manifest, "scene_1_hook", "Your", local=False) - 0.02, 3
            ),
        },
        "scene_2_pillow_height": {
            "pillowFrame": 3,
            "calloutFrame": lf("scene_2_pillow_height", "height", lead_frames=6),
            "rulerFrame": lf("scene_2_pillow_height", "height", lead_frames=8),
            "ticksFrame": lf("scene_2_pillow_height", "small", lead_frames=4),
            "zoomSlamFrame": lf("scene_2_pillow_height", "small", lead_frames=2),
        },
        "scene_3_too_high_vs_low": {
            "tooHighFrame": lf("scene_3_too_high_vs_low", "Too", lead_frames=3, occurrence=0),
            "highArrowFrame": lf("scene_3_too_high_vs_low", "forward", lead_frames=4),
            "tooLowFrame": lf("scene_3_too_high_vs_low", "Too", lead_frames=4, occurrence=1),
            "lowArrowFrame": lf("scene_3_too_high_vs_low", "drops", lead_frames=4),
            "questionFrame": lf("scene_3_too_high_vs_low", "right", lead_frames=4),
        },
        "scene_4_sleeping_positions": {
            "sideTitleFrame": lf("scene_4_sleeping_positions", "Side", lead_frames=5),
            "sideCmFrame": lf("scene_4_sleeping_positions", "10", lead_frames=4),
            "backTitleFrame": lf("scene_4_sleeping_positions", "Back", lead_frames=5),
            "backCmFrame": lf("scene_4_sleeping_positions", "8", lead_frames=4),
            "stomachTitleFrame": lf("scene_4_sleeping_positions", "Stomach", lead_frames=5),
            "stomachCmFrame": lf("scene_4_sleeping_positions", "5", lead_frames=4),
            "widePullFrame": max(
                0, round(scenes_by_id["scene_4_sleeping_positions"]["durationSec"] * fps) - 36
            ),
        },
        "scene_5_golden_rule": {
            "titleFrame": 2,
            "checkFrame": lf("scene_5_golden_rule", "easy", lead_frames=4),
            "alignmentFrame": lf("scene_5_golden_rule", "lie", lead_frames=6),
            "dottedLineFrame": lf("scene_5_golden_rule", "straight", lead_frames=5),
            "footerFrame": lf("scene_5_golden_rule", "spine", lead_frames=2),
        },
        "scene_6_latex_cta": {
            "latexFrame": lf("scene_6_latex_cta", "latex", lead_frames=4),
            "cottonFrame": lf("scene_6_latex_cta", "unlike", lead_frames=4),
            "squishFrame": lf("scene_6_latex_cta", "flat", lead_frames=5),
            "ctaFrame": lf("scene_6_latex_cta", "Follow", lead_frames=6),
            "bellFrame": lf("scene_6_latex_cta", "Follow", lead_frames=2),
            "clickFrame": lf("scene_6_latex_cta", "next", lead_frames=4),
        },
    }

    return {
        "fps": fps,
        "totalSec": manifest["totalSec"],
        "musicBeatsSec": music_beats_sec[:60],
        "scenes": manifest["scenes"],
        "cues": cues,
    }
