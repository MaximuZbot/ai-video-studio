import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * Pure closed-form damped harmonic spring (Zane Hoyer motion system).
 * Heavy objects: freqHz 0.9-1.2, damping 0.55-0.8
 * UI chips & pop-ins: freqHz 2.0-2.6, damping 0.38-0.5 (visible overshoot)
 */
export function dampedSpring(
  tSec: number,
  freqHz = 2.2,
  damping = 0.45
): number {
  if (tSec <= 0) return 0;
  if (tSec > 2.5 && damping > 0.35) return 1;
  const w = 2 * Math.PI * freqHz;
  const z = Math.max(0.05, Math.min(0.99, damping));
  const wd = w * Math.sqrt(1 - z * z);
  const val =
    1 -
    Math.exp(-z * w * tSec) *
      (Math.cos(wd * tSec) + ((z * w) / wd) * Math.sin(wd * tSec));
  return Math.max(-0.15, Math.min(1.35, val));
}

/** Smooth 5th-order Ken Perlin curve for camera glides (no 3-frame snap jumps). */
export function smootherstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / Math.max(1e-6, edge1 - edge0)));
  return t * t * t * (t * (t * 6 - 15) + 10);
}

/**
 * 15 Hz alternating-sign impact kick decaying over 7 frames (claude-animated-shorts).
 * Gives physical crunch on slams/punches without slow wobbling sine waves.
 */
export function impactFlipKick(
  frame: number,
  kickAtFrames: number[],
  strengthPx = 5
): { x: number; y: number; rotDeg: number } {
  let x = 0;
  let y = 0;
  let rotDeg = 0;
  for (const kf of kickAtFrames) {
    const dt = frame - kf;
    if (dt >= 0 && dt <= 7) {
      const sign = dt % 2 === 0 ? 1 : -1;
      const decay = Math.exp(-dt * 0.44);
      x += sign * strengthPx * 0.55 * decay;
      y += sign * strengthPx * decay;
      rotDeg += sign * 0.28 * decay;
    }
  }
  return { x, y, rotDeg };
}

type KineticWordRevealProps = {
  text: string;
  mode?: "skew-rise" | "letter-slam" | "mask-up";
  delayFrames?: number;
  staggerFrames?: number;
  accentColor?: string;
  withSheen?: boolean;
  style?: React.CSSProperties;
};

/**
 * Intentional kinetic headline reveal — per-word or per-letter blur->sharp entrance
 * with optional travelling light sheen once settled.
 */
export const KineticWordReveal: React.FC<KineticWordRevealProps> = ({
  text,
  mode = "skew-rise",
  delayFrames = 0,
  staggerFrames = 2,
  accentColor = "#3BF58F",
  withSheen = true,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tokens = mode === "letter-slam" ? text.split("") : text.split(" ");
  const lastLandFrame = delayFrames + tokens.length * staggerFrames + 10;
  const sheenX = interpolate(frame - lastLandFrame, [0, 18], [-35, 135], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const showSheen = withSheen && frame >= lastLandFrame && frame <= lastLandFrame + 18;

  return (
    <div
      style={{
        position: "relative",
        display: "inline-flex",
        flexWrap: "wrap",
        justifyContent: "center",
        gap: mode === "letter-slam" ? 0 : "0.28em",
        overflow: mode === "mask-up" ? "hidden" : "visible",
        ...style,
      }}
    >
      {tokens.map((tok, i) => {
        const localF = frame - (delayFrames + i * staggerFrames);
        const tSec = Math.max(0, localF / fps);
        const p = dampedSpring(tSec, mode === "letter-slam" ? 2.5 : 1.9, 0.52);
        const opacity = interpolate(localF, [0, 5], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        const blur = interpolate(localF, [0, 8], [14, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

        let transform = "";
        if (mode === "letter-slam") {
          const sc = interpolate(p, [0, 1], [1.65, 1]);
          transform = `scale(${sc.toFixed(3)})`;
        } else if (mode === "skew-rise") {
          const ty = interpolate(p, [0, 1], [34, 0]);
          const skew = interpolate(p, [0, 1], [8, 0]);
          transform = `translateY(${ty.toFixed(1)}px) skewY(${skew.toFixed(1)}deg)`;
        } else {
          const ty = interpolate(p, [0, 1], [48, 0]);
          transform = `translateY(${ty.toFixed(1)}px)`;
        }

        return (
          <span
            key={`${i}_${tok}`}
            style={{
              display: "inline-block",
              whiteSpace: "pre",
              opacity,
              filter: blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : undefined,
              transform,
              transformOrigin: "center bottom",
            }}
          >
            {tok}
          </span>
        );
      })}
      {showSheen && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            pointerEvents: "none",
            background: `linear-gradient(108deg, transparent ${sheenX - 18}%, ${accentColor}55 ${sheenX}%, transparent ${sheenX + 18}%)`,
            mixBlendMode: "screen",
          }}
        />
      )}
    </div>
  );
};

type OdometerNumberProps = {
  value: number;
  suffix?: string;
  prefix?: string;
  delayFrames?: number;
  durationFrames?: number;
  style?: React.CSSProperties;
};

/**
 * Rolling mechanical odometer digit counter with subtle vertical motion blur.
 */
export const OdometerNumber: React.FC<OdometerNumberProps> = ({
  value,
  suffix = "",
  prefix = "",
  delayFrames = 0,
  durationFrames = 24,
  style,
}) => {
  const frame = useCurrentFrame();
  const rawT = smootherstep(0, durationFrames, frame - delayFrames);
  const current = Math.round(rawT * value);
  const vel = rawT > 0.02 && rawT < 0.96 ? 1.8 * Math.sin(rawT * Math.PI) : 0;

  return (
    <span
      style={{
        display: "inline-block",
        fontVariantNumeric: "tabular-nums",
        filter: vel > 0.15 ? `blur(${vel.toFixed(1)}px)` : undefined,
        ...style,
      }}
    >
      {prefix}
      {current.toLocaleString("en-US")}
      {suffix}
    </span>
  );
};

type SimulatedTouchCursorProps = {
  startX: number;
  startY: number;
  targetX: number;
  targetY: number;
  moveStartFrame: number;
  clickFrame: number;
  accentColor?: string;
};

/**
 * Curved easing cursor + press squish + radial touch ripple (Zane Hoyer interactive rule).
 */
export const SimulatedTouchCursor: React.FC<SimulatedTouchCursorProps> = ({
  startX,
  startY,
  targetX,
  targetY,
  moveStartFrame,
  clickFrame,
  accentColor = "#3BF58F",
}) => {
  const frame = useCurrentFrame();
  if (frame < moveStartFrame || frame > clickFrame + 24) return null;

  const t = smootherstep(moveStartFrame, clickFrame - 3, frame);
  const ctrlX = (startX + targetX) * 0.5 + 75;
  const ctrlY = (startY + targetY) * 0.5 - 45;
  const inv = 1 - t;
  const cx = inv * inv * startX + 2 * inv * t * ctrlX + t * t * targetX;
  const cy = inv * inv * startY + 2 * inv * t * ctrlY + t * t * targetY;

  const isPressed = frame >= clickFrame - 1 && frame <= clickFrame + 4;
  const cursorScale = isPressed ? 0.82 : 1.0;

  const rippleDt = frame - clickFrame;
  const showRipple = rippleDt >= 0 && rippleDt <= 18;
  const rippleR = interpolate(rippleDt, [0, 18], [10, 74], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const rippleOp = interpolate(rippleDt, [0, 18], [0.75, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
      {showRipple && (
        <div
          style={{
            position: "absolute",
            left: targetX - rippleR,
            top: targetY - rippleR,
            width: rippleR * 2,
            height: rippleR * 2,
            borderRadius: "50%",
            border: `3.5px solid ${accentColor}`,
            backgroundColor: `${accentColor}22`,
            opacity: rippleOp,
          }}
        />
      )}
      <div
        style={{
          position: "absolute",
          left: cx - 10,
          top: cy - 6,
          transform: `scale(${cursorScale})`,
          transformOrigin: "8px 4px",
          filter: "drop-shadow(0 6px 14px rgba(0,0,0,0.55))",
        }}
      >
        <svg width={44} height={44} viewBox="0 0 32 32" fill="none">
          <path
            d="M6 4 L25 14 L16 17 L13 26 Z"
            fill="#FFFFFF"
            stroke="#0A0E17"
            strokeWidth={2}
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </div>
  );
};

type AnamorphicCutStreakProps = {
  triggerFrame: number;
  color?: string;
  durationFrames?: number;
};

/**
 * Elliptical soft brand-glow light flare for seamless match cuts (never rectangular).
 */
export const AnamorphicCutStreak: React.FC<AnamorphicCutStreakProps> = ({
  triggerFrame,
  color = "#22D3EE",
  durationFrames = 10,
}) => {
  const frame = useCurrentFrame();
  const dt = frame - triggerFrame;
  if (dt < -2 || dt > durationFrames) return null;

  const p = interpolate(dt, [-2, durationFrames * 0.3, durationFrames], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const sx = interpolate(dt, [-2, durationFrames], [0.45, 1.35], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ pointerEvents: "none", justifyContent: "center", alignItems: "center" }}>
      <div
        style={{
          width: "96%",
          height: 110,
          borderRadius: "50%",
          opacity: p * 0.78,
          transform: `scaleX(${sx.toFixed(3)})`,
          background: `radial-gradient(ellipse closest-side, #FFFFFF 0%, ${color}CC 28%, ${color}00 100%)`,
          mixBlendMode: "screen",
        }}
      />
    </AbsoluteFill>
  );
};

/**
 * 5-layer compositing order matching studio talking-head & 3D depth-split specs:
 * gradedPlate -> behindSubject -> subjectCutout -> inFrontOfSubject -> foregroundUi
 */
export const DepthSplitStage: React.FC<{
  gradedPlate: React.ReactNode;
  behindSubject?: React.ReactNode;
  subjectCutout: React.ReactNode;
  inFrontOfSubject?: React.ReactNode;
  foregroundUi?: React.ReactNode;
}> = ({
  gradedPlate,
  behindSubject,
  subjectCutout,
  inFrontOfSubject,
  foregroundUi,
}) => {
  return (
    <AbsoluteFill>
      <AbsoluteFill>{gradedPlate}</AbsoluteFill>
      {behindSubject && <AbsoluteFill>{behindSubject}</AbsoluteFill>}
      <AbsoluteFill>{subjectCutout}</AbsoluteFill>
      {inFrontOfSubject && <AbsoluteFill>{inFrontOfSubject}</AbsoluteFill>}
      {foregroundUi && <AbsoluteFill>{foregroundUi}</AbsoluteFill>}
    </AbsoluteFill>
  );
};
