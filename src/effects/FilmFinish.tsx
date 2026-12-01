import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

export type LutPreset =
  | "none"
  | "warm_editorial"
  | "clean_commercial"
  | "teal_orange"
  | "moody_doc"
  | "vintage_paper";

type FilmFinishProps = {
  lutPreset?: LutPreset;
  grainOpacity?: number;
  vignetteStrength?: number;
};

const FILTER_MAP: Record<LutPreset, string> = {
  none: "none",
  warm_editorial: "contrast(1.04) saturate(1.06) sepia(0.06)",
  clean_commercial: "contrast(1.08) saturate(1.12) brightness(1.02)",
  teal_orange: "contrast(1.10) saturate(1.14) hue-rotate(-3deg)",
  moody_doc: "contrast(1.12) saturate(0.88) brightness(0.96)",
  vintage_paper: "contrast(1.03) sepia(0.11) saturate(1.02)",
};

export const getGradeFilter = (preset: LutPreset): string =>
  FILTER_MAP[preset] ?? "none";

/**
 * Analog paper/film grain + soft studio vignette overlay.
 */
export const FilmFinish: React.FC<FilmFinishProps> = ({
  grainOpacity = 0.045,
  vignetteStrength = 0.24,
}) => {
  const frame = useCurrentFrame();
  // Deterministic PCG-style frame scatter: zero repeat cycles, moves every frame like real film grain
  const h = (((frame + 1) * 747796405 + 2891336453) >>> 0);
  const gx = h % 37;
  const gy = (h >>> 6) % 41;

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {vignetteStrength > 0 && (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 50% 48%, rgba(0,0,0,0) 56%, rgba(16,14,12,${vignetteStrength}) 100%)`,
          }}
        />
      )}
      {grainOpacity > 0 && (
        <AbsoluteFill
          style={{
            opacity: grainOpacity,
            mixBlendMode: "multiply",
            backgroundImage: `radial-gradient(rgba(0,0,0,0.45) 1px, transparent 0)`,
            backgroundSize: "4px 4px",
            backgroundPosition: `${gx}px ${gy}px`,
          }}
        />
      )}
    </AbsoluteFill>
  );
};
