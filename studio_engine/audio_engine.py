"""
audio_engine.py - Audio diagnostics, vocal mastering, beat/silence detection,
auto-ducking mix, and timestamped narration synthesis for AI Video Studio.
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import find_peaks


@dataclass(frozen=True)
class AudioReport:
    path: str
    duration_sec: float
    sample_rate: int
    channels: int
    integrated_lufs: float | None
    true_peak_db: float | None
    silences: list[dict[str, float]]
    estimated_bpm: float | None
    beats_sec: list[float]


def _run(cmd: list[str], capture: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        check=True,
        text=True,
        capture_output=capture,
        encoding="utf-8",
        errors="replace",
    )


def probe_media_info(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Audio/media file not found: {path}")
    res = _run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,sample_rate,channels",
        "-of", "json", str(path),
    ])
    data = json.loads(res.stdout)
    duration = float(data.get("format", {}).get("duration", 0.0))
    audio_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "audio"),
        {},
    )
    return {
        "duration_sec": round(duration, 4),
        "sample_rate": int(audio_stream.get("sample_rate", 48000)),
        "channels": int(audio_stream.get("channels", 2)),
    }


def measure_loudness(path: Path) -> tuple[float | None, float | None]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    lufs_matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", res.stderr)
    peak_matches = re.findall(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", res.stderr)
    lufs = float(lufs_matches[-1]) if lufs_matches else None
    peak = float(peak_matches[-1]) if peak_matches else None
    return lufs, peak


def detect_silences(path: Path, noise_db: float = -32.0, min_dur: float = 0.30) -> list[dict[str, float]]:
    res = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(path),
            "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}",
            "-f", "null", "-",
        ],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    silences: list[dict[str, float]] = []
    cur_start: float | None = None
    for line in res.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        m_end = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if m_start:
            cur_start = float(m_start.group(1))
        elif m_end and cur_start is not None:
            silences.append({
                "start": round(cur_start, 3),
                "end": round(float(m_end.group(1)), 3),
                "duration": round(float(m_end.group(2)), 3),
            })
            cur_start = None
    return silences


def detect_beats(path: Path, min_beat_gap_sec: float = 0.30) -> tuple[float | None, list[float]]:
    sr = 16000
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    samples = np.frombuffer(proc.stdout, dtype=np.float32)
    if samples.size < sr:
        return None, []

    hop = int(sr * 0.02)  # 20ms frames
    n_frames = samples.size // hop
    frames = samples[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    onset = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
    threshold = float(np.mean(onset) + 1.5 * np.std(onset))
    distance = max(1, int(min_beat_gap_sec / 0.02))
    peaks, _ = find_peaks(onset, height=threshold, distance=distance)
    beats = [round(float(p * 0.02), 3) for p in peaks]
    if len(beats) < 4:
        return None, beats
    intervals = np.diff(beats)
    valid = intervals[(intervals > 0.25) & (intervals < 1.5)]
    bpm = round(60.0 / float(np.median(valid)), 1) if valid.size > 0 else None
    return bpm, beats


def analyze_audio(path: Path) -> AudioReport:
    info = probe_media_info(path)
    lufs, peak = measure_loudness(path)
    silences = detect_silences(path)
    bpm, beats = detect_beats(path)
    return AudioReport(
        path=str(path),
        duration_sec=info["duration_sec"],
        sample_rate=info["sample_rate"],
        channels=info["channels"],
        integrated_lufs=lufs,
        true_peak_db=peak,
        silences=silences,
        estimated_bpm=bpm,
        beats_sec=beats,
    )


def master_voice(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -14.0,
    tighten_silence: bool = False,
    max_gap_sec: float = 0.22,
) -> Path:
    """Clean, warm, compress, and loudness-normalize dialogue/voiceover."""
    if not input_path.exists():
        raise FileNotFoundError(f"Voice input not found: {input_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    vocal_chain = ",".join([
        "highpass=f=80",
        "afftdn=nf=-25",
        "equalizer=f=180:t=q:w=1.2:g=1.5",
        "equalizer=f=3200:t=q:w=1.4:g=2.0",
        "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2",
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=8",
    ])

    if not tighten_silence:
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(input_path),
            "-af", vocal_chain, "-ar", "48000", "-ac", "2", str(output_path),
        ])
        return output_path

    with tempfile.TemporaryDirectory() as tmp:
        cleaned = Path(tmp) / "cleaned.wav"
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(input_path),
            "-af", vocal_chain, "-ar", "48000", "-ac", "2", str(cleaned),
        ])
        info = probe_media_info(cleaned)
        total = info["duration_sec"]
        silences = detect_silences(cleaned, noise_db=-34.0, min_dur=max_gap_sec + 0.12)
        if not silences:
            _run(["ffmpeg", "-y", "-v", "error", "-i", str(cleaned), str(output_path)])
            return output_path

        keep_ranges: list[tuple[float, float]] = []
        cursor = 0.0
        pad = max_gap_sec / 2.0
        for s in silences:
            seg_end = min(total, s["start"] + pad)
            if seg_end > cursor + 0.05:
                keep_ranges.append((cursor, seg_end))
            cursor = max(cursor, s["end"] - pad)
        if total > cursor + 0.05:
            keep_ranges.append((cursor, total))

        if not keep_ranges:
            _run(["ffmpeg", "-y", "-v", "error", "-i", str(cleaned), str(output_path)])
            return output_path

        filters: list[str] = []
        labels: list[str] = []
        for idx, (st, en) in enumerate(keep_ranges):
            dur = en - st
            fade = min(0.015, dur / 4.0)
            lbl = f"[s{idx}]"
            filters.append(
                f"[0:a]atrim=start={st:.3f}:end={en:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:d={fade:.3f},afade=t=out:st={max(0.0, dur - fade):.3f}:d={fade:.3f}{lbl}"
            )
            labels.append(lbl)
        filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1[outa]")
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(cleaned),
            "-filter_complex", ";".join(filters), "-map", "[outa]",
            "-ar", "48000", "-ac", "2", str(output_path),
        ])
    return output_path


def _restore_punctuation(words: list[dict[str, Any]], source_text: str) -> list[dict[str, Any]]:
    """Attach trailing punctuation from source_text tokens back onto WordBoundary tokens."""
    src_tokens = source_text.split()
    src_idx = 0
    out: list[dict[str, Any]] = []
    for w in words:
        raw = w["text"].strip()
        clean_w = re.sub(r"[^\w]", "", raw).lower()
        display = raw
        for j in range(src_idx, min(len(src_tokens), src_idx + 4)):
            clean_s = re.sub(r"[^\w]", "", src_tokens[j]).lower()
            if clean_s == clean_w or (clean_w and clean_s.startswith(clean_w)):
                display = src_tokens[j]
                src_idx = j + 1
                break
        out.append({**w, "text": display})
    return out


def _tighten_scene_and_remap(
    raw_mp3: Path,
    out_wav: Path,
    words: list[dict[str, Any]],
    max_gap_sec: float = 0.14,
) -> tuple[float, list[dict[str, Any]]]:
    """Trim bloated internal TTS pauses while accurately remapping word timestamps."""
    info = probe_media_info(raw_mp3)
    total = info["duration_sec"]
    silences = detect_silences(raw_mp3, noise_db=-34.0, min_dur=max_gap_sec + 0.12)
    if not silences:
        _run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3), "-ar", "48000", "-ac", "2", str(out_wav)])
        return total, words

    keep_ranges: list[tuple[float, float]] = []
    cursor = 0.0
    pad = max_gap_sec / 2.0
    for s in silences:
        seg_end = min(total, s["start"] + pad)
        if seg_end > cursor + 0.04:
            keep_ranges.append((cursor, seg_end))
        cursor = max(cursor, s["end"] - pad)
    if total > cursor + 0.04:
        keep_ranges.append((cursor, total))

    if not keep_ranges:
        _run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3), "-ar", "48000", "-ac", "2", str(out_wav)])
        return total, words

    filters: list[str] = []
    labels: list[str] = []
    out_offsets: list[tuple[float, float, float]] = []  # (orig_start, orig_end, new_start)
    new_cursor = 0.0
    for idx, (st, en) in enumerate(keep_ranges):
        dur = en - st
        fade = min(0.012, dur / 4.0)
        lbl = f"[s{idx}]"
        filters.append(
            f"[0:a]atrim=start={st:.3f}:end={en:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={fade:.3f},afade=t=out:st={max(0.0, dur - fade):.3f}:d={fade:.3f}{lbl}"
        )
        labels.append(lbl)
        out_offsets.append((st, en, new_cursor))
        new_cursor += dur

    filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1[outa]")
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
        "-filter_complex", ";".join(filters), "-map", "[outa]",
        "-ar", "48000", "-ac", "2", str(out_wav),
    ])

    def _remap(t_sec: float) -> float:
        for st, en, new_st in out_offsets:
            if t_sec <= st:
                return new_st
            if st <= t_sec <= en:
                return new_st + (t_sec - st)
        return new_cursor

    remapped: list[dict[str, Any]] = []
    for w in words:
        s_new = round(_remap(w["startMs"] / 1000.0) * 1000.0, 1)
        e_new = round(max(s_new + 40.0, _remap(w["endMs"] / 1000.0) * 1000.0), 1)
        remapped.append({**w, "startMs": s_new, "endMs": e_new})

    new_dur = probe_media_info(out_wav)["duration_sec"]
    return new_dur, remapped


def mix_master_audio(
    voice_path: Path | None,
    music_path: Path | None,
    sfx_cues: list[dict[str, Any]],
    output_path: Path,
    total_sec: float,
    music_gain_db: float = -17.0,
    duck_ratio: float = 6.0,
    target_lufs: float = -14.0,
    room_tone_path: Path | None = None,
    room_tone_db: float = -34.0,
    music_drop_windows: list[dict[str, float]] | None = None,
    aac_lead_sec: float = 0.043,
) -> Path:
    """
    Mix voiceover + sidechain-ducked music bed (with optional contrastive drop windows)
    + room-tone floor + AAC-priming-compensated SFX cues, normalized to -14 LUFS.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = []
    filters: list[str] = []
    mix_labels: list[str] = []

    idx = 0
    voice_idx: int | None = None
    if voice_path is not None:
        if not voice_path.exists():
            raise FileNotFoundError(f"Voice path not found: {voice_path}")
        voice_idx = idx
        inputs.extend(["-i", str(voice_path)])
        filters.append(f"[{voice_idx}:a]aresample=48000,apad=whole_dur={total_sec:.3f},atrim=0:{total_sec:.3f},asplit=2[v_mix][v_sc]")
        mix_labels.append("[v_mix]")
        idx += 1

    if room_tone_path is not None and room_tone_path.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(room_tone_path)])
        filters.append(
            f"[{idx}:a]aresample=48000,atrim=0:{total_sec:.3f},asetpts=PTS-STARTPTS,"
            f"volume={room_tone_db}dB[room_bed]"
        )
        mix_labels.append("[room_bed]")
        idx += 1

    if music_path is not None:
        if not music_path.exists():
            raise FileNotFoundError(f"Music path not found: {music_path}")
        m_idx = idx
        inputs.extend(["-stream_loop", "-1", "-i", str(music_path)])
        fade_out_start = max(0.0, total_sec - 1.2)
        drop_filters = ""
        for w in music_drop_windows or []:
            ws = float(w["start_sec"])
            we = float(w["end_sec"])
            ddb = float(w.get("drop_db", -24.0))
            drop_filters += f",volume=volume={ddb}dB:enable='between(t,{ws:.3f},{we:.3f})'"
        base_music = (
            f"[{m_idx}:a]aresample=48000,atrim=0:{total_sec:.3f},asetpts=PTS-STARTPTS,"
            f"volume={music_gain_db}dB{drop_filters},afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_start:.3f}:d=1.2"
        )
        if voice_idx is not None:
            filters.append(f"{base_music}[m_pre]")
            filters.append(
                f"[m_pre][v_sc]sidechaincompress=threshold=0.025:ratio={duck_ratio}:attack=25:release=380:makeup=1[m_duck]"
            )
            mix_labels.append("[m_duck]")
        else:
            filters.append(f"{base_music}[m_duck]")
            mix_labels.append("[m_duck]")
        idx += 1

    for s_num, cue in enumerate(sfx_cues):
        sfx_path = Path(cue["path"])
        if not sfx_path.exists():
            raise FileNotFoundError(f"SFX path not found: {sfx_path}")
        adj_sec = max(0.0, float(cue["time_sec"]) - aac_lead_sec)
        delay_ms = int(round(adj_sec * 1000))
        gain_db = float(cue.get("gain_db", -12.0))
        inputs.extend(["-i", str(sfx_path)])
        lbl = f"[sfx{s_num}]"
        filters.append(
            f"[{idx}:a]aresample=48000,volume={gain_db}dB,adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_sec:.3f},atrim=0:{total_sec:.3f}{lbl}"
        )
        mix_labels.append(lbl)
        idx += 1

    if not mix_labels:
        raise ValueError("At least one audio source (voice, music, or sfx) is required.")

    if len(mix_labels) == 1:
        filters.append(f"{mix_labels[0]}loudnorm=I={target_lufs}:TP=-1.2:LRA=5[finala]")
    else:
        filters.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            f"alimiter=limit=0.92,loudnorm=I={target_lufs}:TP=-1.2:LRA=5[finala]"
        )

    _run([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[finala]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(output_path),
    ])
    return output_path


async def _synth_scene_async(
    text: str,
    out_mp3: Path,
    voice: str,
    rate: str,
) -> list[dict[str, Any]]:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    with open(out_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_ms = chunk["offset"] / 10_000.0
                dur_ms = chunk["duration"] / 10_000.0
                words.append({
                    "text": chunk["text"],
                    "startMs": round(start_ms, 1),
                    "endMs": round(start_ms + dur_ms, 1),
                })
    return words


def synthesize_narration(
    scenes: list[dict[str, Any]],
    output_wav: Path,
    output_manifest_json: Path,
    voice: str = "en-IN-PrabhatNeural",
    rate: str = "+7%",
    inter_scene_gap_sec: float = 0.16,
    tighten_silence: bool = True,
    max_gap_sec: float = 0.14,
) -> dict[str, Any]:
    """
    Synthesize scene-by-scene narration with silence tightening, punctuation restoration,
    exact word-level caption timestamps, and mastered broadcast audio.
    """
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    output_manifest_json.parent.mkdir(parents=True, exist_ok=True)

    timeline_scenes: list[dict[str, Any]] = []
    all_words: list[dict[str, Any]] = []
    cursor_sec = 0.0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        concat_inputs: list[str] = []
        filter_parts: list[str] = []
        concat_labels: list[str] = []

        for i, sc in enumerate(scenes):
            raw_mp3 = tmp_dir / f"scene_{i}.mp3"
            scene_wav = tmp_dir / f"scene_{i}.wav"
            words = asyncio.run(_synth_scene_async(sc["text"], raw_mp3, voice=voice, rate=rate))
            words = _restore_punctuation(words, sc["text"])

            if tighten_silence:
                dur, words = _tighten_scene_and_remap(raw_mp3, scene_wav, words, max_gap_sec=max_gap_sec)
            else:
                dur = probe_media_info(raw_mp3)["duration_sec"]
                _run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3), "-ar", "48000", "-ac", "2", str(scene_wav)])

            gap = float(sc.get("post_gap_sec", inter_scene_gap_sec))
            padded_dur = round(dur + gap, 3)

            scene_start_ms = cursor_sec * 1000.0
            scene_words: list[dict[str, Any]] = []
            for w in words:
                item = {
                    "text": f" {w['text']}" if all_words else w["text"],
                    "cleanText": re.sub(r"[^\w\-]", "", w["text"]).lower(),
                    "startMs": round(scene_start_ms + w["startMs"], 1),
                    "endMs": round(scene_start_ms + w["endMs"], 1),
                    "timestampMs": round(scene_start_ms + w["startMs"], 1),
                    "localMs": round(w["startMs"], 1),
                    "sceneId": sc["id"],
                    "confidence": 1.0,
                }
                all_words.append(item)
                scene_words.append(item)

            timeline_scenes.append({
                "id": sc["id"],
                "startSec": round(cursor_sec, 3),
                "speechEndSec": round(cursor_sec + dur, 3),
                "endSec": round(cursor_sec + padded_dur, 3),
                "durationSec": padded_dur,
                "text": sc["text"],
                "words": scene_words,
            })
            cursor_sec += padded_dur

            concat_inputs.extend(["-i", str(scene_wav)])
            lbl = f"[a{i}]"
            filter_parts.append(
                f"[{i}:a]aresample=48000,apad=whole_dur={padded_dur:.3f},atrim=0:{padded_dur:.3f}{lbl}"
            )
            concat_labels.append(lbl)

        joined_raw = tmp_dir / "joined_raw.wav"
        filter_parts.append(f"{''.join(concat_labels)}concat=n={len(concat_labels)}:v=0:a=1[outa]")
        _run([
            "ffmpeg", "-y", "-v", "error", *concat_inputs,
            "-filter_complex", ";".join(filter_parts),
            "-map", "[outa]", "-ar", "48000", "-ac", "2", str(joined_raw),
        ])
        master_voice(joined_raw, output_wav, target_lufs=-14.0, tighten_silence=False)

    manifest = {
        "voice": voice,
        "totalSec": round(cursor_sec, 3),
        "scenes": timeline_scenes,
        "captions": [
            {k: v for k, v in w.items() if k in ("text", "startMs", "endMs", "timestampMs", "confidence")}
            for w in all_words
        ],
    }
    output_manifest_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 3 and sys.argv[1] == "analyze":
        rep = analyze_audio(Path(sys.argv[2]))
        print(json.dumps(asdict(rep), indent=2))
    else:
        print("Usage: python audio_engine.py analyze <audio_or_video_path>")
