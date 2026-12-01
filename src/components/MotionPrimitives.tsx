import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

type SpringPopProps = {
  children: React.ReactNode;
  delayFrames?: number;
  fromY?: number;
  fromX?: number;
  fromScale?: number;
  rotateDeg?: number;
  damping?: number;
  stiffness?: number;
  style?: React.CSSProperties;
};

/**
 * After Effects-style overshoot spring entrance for cutouts, badges, and stickers.
 */
export const SpringPop: React.FC<SpringPopProps> = ({
  children,
  delayFrames = 0,
  fromY = 36,
  fromX = 0,
  fromScale = 0.86,
  rotateDeg = 0,
  damping = 13,
  stiffness = 150,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const prog = spring({
    frame: Math.max(0, frame - delayFrames),
    fps,
    config: { damping, stiffness, mass: 0.85 },
  });

  const opacity = interpolate(frame - delayFrames, [0, 6], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const tx = interpolate(prog, [0, 1], [fromX, 0]);
  const ty = interpolate(prog, [0, 1], [fromY, 0]);
  const sc = interpolate(prog, [0, 1], [fromScale, 1]);

  return (
    <div
      style={{
        ...style,
        opacity,
        transform: `translate(${tx}px, ${ty}px) scale(${sc}) rotate(${rotateDeg}deg)`,
        transformOrigin: "center center",
      }}
    >
      {children}
    </div>
  );
};

type PaperFloatProps = {
  children: React.ReactNode;
  ampY?: number;
  ampRot?: number;
  speed?: number;
  phase?: number;
  style?: React.CSSProperties;
};

/**
 * Subtle organic motion so paper-collage cutouts feel alive rather than static slides.
 */
export const PaperFloat: React.FC<PaperFloatProps> = ({
  children,
  ampY = 6,
  ampRot = 0.7,
  speed = 0.045,
  phase = 0,
  style,
}) => {
  const frame = useCurrentFrame();
  const dy = Math.sin(frame * speed + phase) * ampY;
  const drot = Math.cos(frame * speed * 0.8 + phase) * ampRot;

  return (
    <div
      style={{
        ...style,
        transform: `translateY(${dy}px) rotate(${drot}deg)`,
        transformOrigin: "center center",
      }}
    >
      {children}
    </div>
  );
};

type WipeRevealProps = {
  children: React.ReactNode;
  delayFrames?: number;
  durationFrames?: number;
  direction?: "left-to-right" | "top-to-bottom" | "bottom-to-top";
  style?: React.CSSProperties;
};

export const WipeReveal: React.FC<WipeRevealProps> = ({
  children,
  delayFrames = 0,
  durationFrames = 18,
  direction = "left-to-right",
  style,
}) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame - delayFrames, [0, durationFrames], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const clipPath =
    direction === "left-to-right"
      ? `inset(0 ${100 - t}% 0 0)`
      : direction === "top-to-bottom"
        ? `inset(0 0 ${100 - t}% 0)`
        : `inset(${100 - t}% 0 0 0)`;

  return <div style={{ ...style, clipPath }}>{children}</div>;
};

type PulseBeatProps = {
  children: React.ReactNode;
  minScale?: number;
  maxScale?: number;
  periodFrames?: number;
  style?: React.CSSProperties;
};

export const PulseBeat: React.FC<PulseBeatProps> = ({
  children,
  minScale = 0.96,
  maxScale = 1.07,
  periodFrames = 24,
  style,
}) => {
  const frame = useCurrentFrame();
  const s = interpolate(
    Math.sin((frame / periodFrames) * Math.PI * 2),
    [-1, 1],
    [minScale, maxScale]
  );

  return (
    <div
      style={{
        ...style,
        transform: `scale(${s})`,
        transformOrigin: "center center",
      }}
    >
      {children}
    </div>
  );
};
