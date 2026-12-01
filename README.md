# AI Video Studio

A programmatic video & audio production engine combining **Remotion 4**, **GLSL Transitions (`gl-transitions`)**, **FFmpeg Audio DSP**, **3D `.cube` LUT generation**, **torn-paper cutout extraction**, and an **interactive timeline NLE server**.

---

## How It Works (Architecture)

```mermaid
flowchart LR
    A[studio_engine/audio_engine.py\nFFmpeg Vocal Mastering + Sidechain Ducking + -14 LUFS] --> D[edit_plan.json / timeline_compiler.py]
    B[studio_engine/cutout_maker.py\nOpenCV GrabCut + Torn Paper Border + Grain] --> C[Remotion 4 Composition\nMotionPrimitives + FilmFinish + gl-transitions]
    E[studio_engine/lut_pack.py\n33x33x33 .cube 3D LUTs] --> C
    D --> C
    C --> F[studio_engine/qa_reel.py & post_master.py\nContact Sheet QA + Final MP4]
```

### Core Components
- **Audio DSP Pipeline (`studio_engine/audio_engine.py`):** Measures EBU R128 loudness (`LUFS`), true peak, silences, and BPM; runs vocal cleanup (`highpass`, `afftdn`, `acompressor`), sidechain auto-ducking music mixes, and SFX delay alignment.
- **Torn-Paper Cutouts (`studio_engine/cutout_maker.py`, `polish_cutouts.py`):** Uses OpenCV background segmentation and Sobel edge barriers to cut subjects cleanly and wrap them in organic paper borders with deterministic grain and drop shadows.
- **3D LUT Generator (`studio_engine/lut_pack.py`):** Generates 33×33×33 `.cube` LUT files (`warm_editorial`, `clean_commercial`, `teal_orange`, `moody_doc`, `vintage_paper`).
- **Remotion Motion Primitives & Shaders (`src/components/`, `src/effects/`):** Reusable `SpringPop`, `PaperFloat`, `WipeReveal`, `PulseBeat`, TikTok-style word-highlight `CaptionsOverlay`, `SafeZoneOverlay`, and `gl-transitions` GLSL transitions.
- **NLE Preview & QA (`studio_engine/nle_server.py`, `timeline_compiler.py`, `qa_reel.py`):** Browser timeline preview UI (`studio_ui/`) plus automated QA contact-sheet extraction.

---

## Quick Start

### 1. Remotion Studio
```bash
npm install
npx remotion studio src/index.ts --port 3100
```

### 2. Render Sample MP4
```bash
npx remotion render src/index.ts DemoReel out/demo_reel.mp4
```

### 3. Python Audio & Cutout Engine
```bash
pip install -r studio_engine/requirements.txt
python studio_engine/lut_pack.py
python studio_engine/cutout_maker.py --input path/to/image.jpg --output path/to/cutout.png
```

---

## License
Released under the [MIT License](LICENSE).
