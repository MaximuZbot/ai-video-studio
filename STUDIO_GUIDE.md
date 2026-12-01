# AI Video Studio — Architecture & Pipeline Guide

Reference guide for shared motion primitives, camera/effects engines, Python audio DSP, and 3-gate visual QA tooling inside `ai-video-studio`.

---

## 1. Studio Toolkits
- **Motion, Camera & Finishing Engines:**
  - [`src/components/PremiumMotion.tsx`](src/components/PremiumMotion.tsx) — `dampedSpring`, `smootherstep`, `impactFlipKick`, `KineticWordReveal`, `OdometerNumber`, `SimulatedTouchCursor`, `AnamorphicCutStreak`, `DepthSplitStage`.
  - [`src/components/CameraRig.tsx`](src/components/CameraRig.tsx) — Virtual keyframed camera with drift + `shakeAtFrames` + `kickAtFrames`.
  - [`src/effects/FilmFinish.tsx`](src/effects/FilmFinish.tsx) & [`src/effects/Transitions.tsx`](src/effects/Transitions.tsx) — PCG temporal film grain, `.cube` grade mapping, Studio-safe & GLSL transitions.
- **Audio, Color & Automated QA (`studio_engine/`):**
  - [`studio_engine/audio_engine.py`](studio_engine/audio_engine.py) — Voice mastering, side-chain ducked music mix, LUFS/peak metering.
  - [`studio_engine/lut_pack.py`](studio_engine/lut_pack.py) & [`studio_engine/post_master.py`](studio_engine/post_master.py) — Tetrahedral 33×33×33 `.cube` 3D LUT grading + FastStart H.264 MP4 export.
  - [`studio_engine/cutout_maker.py`](studio_engine/cutout_maker.py) & [`studio_engine/polish_cutouts.py`](studio_engine/polish_cutouts.py) — OpenCV subject segmentation + organic torn-paper borders.
  - [`studio_engine/qa_reel.py`](studio_engine/qa_reel.py) — 6-gate audit (`duration_parity`, `48 kHz`, `-14 LUFS`, `true_peak <= -0.8 dBTP`, dead-black/frozen-frame detection, and contact sheet verification).
  - [`studio_engine/nle_server.py`](studio_engine/nle_server.py) & [`studio_ui/index.html`](studio_ui/index.html) — Local interactive timeline preview server.

---

## 2. Recommended 3-Gate Production Workflow
1. **Gate 1 — Asset / Character Reference Approval:** Verify key visual references before scene assembly.
2. **Gate 2 — Keyframe Storyboard Approval:** Render still frames across peak moments to verify layout, typography, safe zones, and lighting.
3. **Gate 3 — Audio-First Render & 6-Gate QA:** Mix voice/music to `-14 LUFS`, render Remotion MP4, apply `.cube` LUT grade via `post_master.py`, and run `qa_reel.py`.
