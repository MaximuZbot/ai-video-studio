import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

type SvgStrokeProps = {
  delayFrames?: number;
  durationFrames?: number;
  color?: string;
  strokeWidth?: number;
  style?: React.CSSProperties;
};

function useDrawProgress(delayFrames: number, durationFrames: number): number {
  const frame = useCurrentFrame();
  return interpolate(frame - delayFrames, [0, durationFrames], [0, 1], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
}

/** Hand-drawn animated SVG oval circle for calling out numbers/badges. */
export const SvgCircleCallout: React.FC<
  SvgStrokeProps & { width?: number; height?: number }
> = ({
  delayFrames = 0,
  durationFrames = 16,
  color = "#B3261E",
  strokeWidth = 7,
  width = 360,
  height = 140,
  style,
}) => {
  const p = useDrawProgress(delayFrames, durationFrames);
  const len = 820;
  if (p <= 0.01) return null;

  return (
    <svg
      width={width}
      height={height}
      viewBox="0 0 360 140"
      fill="none"
      style={{ pointerEvents: "none", ...style }}
    >
      <path
        d="M 188 12 C 292 8, 348 38, 346 72 C 344 108, 272 130, 178 128 C 72 126, 14 102, 16 68 C 18 32, 92 14, 206 18"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - p)}
      />
    </svg>
  );
};

/** Hand-drawn animated SVG highlighter sweep under key phrases. */
export const SvgHighlighterSweep: React.FC<
  SvgStrokeProps & { width?: number; height?: number }
> = ({
  delayFrames = 0,
  durationFrames = 14,
  color = "rgba(179, 38, 30, 0.85)",
  strokeWidth = 10,
  width = 480,
  height = 36,
  style,
}) => {
  const p = useDrawProgress(delayFrames, durationFrames);
  const len = 520;
  if (p <= 0.01) return null;

  return (
    <svg
      width={width}
      height={height}
      viewBox="0 0 480 36"
      fill="none"
      style={{ pointerEvents: "none", ...style }}
    >
      <path
        d="M 10 20 Q 140 12 245 18 T 470 16"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - p)}
      />
    </svg>
  );
};

/** Animated SVG curved warning arc showing cervical neck strain angle. */
export const SvgNeckStrainArc: React.FC<
  SvgStrokeProps & { flip?: boolean }
> = ({
  delayFrames = 0,
  durationFrames = 16,
  color = "#D32F2F",
  strokeWidth = 7,
  flip = false,
  style,
}) => {
  const p = useDrawProgress(delayFrames, durationFrames);
  const len = 260;
  if (p <= 0.01) return null;

  return (
    <svg
      width={150}
      height={120}
      viewBox="0 0 150 120"
      fill="none"
      style={{
        pointerEvents: "none",
        transform: flip ? "scaleY(-1)" : undefined,
        ...style,
      }}
    >
      <path
        d="M 18 92 C 42 28, 96 22, 128 54"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - p)}
      />
      <path
        d="M 110 56 L 130 57 L 126 36"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={p > 0.75 ? 1 : 0}
      />
    </svg>
  );
};
