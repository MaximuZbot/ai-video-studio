import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";

export type CameraKeyframe = {
  frame: number;
  scale?: number;
  x?: number;
  y?: number;
  rotateDeg?: number;
};

type CameraRigProps = {
  children: React.ReactNode;
  keyframes: CameraKeyframe[];
  driftAmp?: number;
  shakeAtFrames?: number[];
  shakeStrength?: number;
  /** 15 Hz alternating-sign impact kick decaying over 7 frames (claude-animated-shorts spec). */
  kickAtFrames?: number[];
  kickStrength?: number;
};

function evalKeyframes(
  frame: number,
  keyframes: CameraKeyframe[]
): Required<Omit<CameraKeyframe, "frame">> {
  if (keyframes.length === 0) {
    return { scale: 1, x: 0, y: 0, rotateDeg: 0 };
  }
  const sorted = [...keyframes].sort((a, b) => a.frame - b.frame);
  const first = sorted[0];
  if (frame <= first.frame) {
    return {
      scale: first.scale ?? 1,
      x: first.x ?? 0,
      y: first.y ?? 0,
      rotateDeg: first.rotateDeg ?? 0,
    };
  }
  const last = sorted[sorted.length - 1];
  if (frame >= last.frame) {
    return {
      scale: last.scale ?? 1,
      x: last.x ?? 0,
      y: last.y ?? 0,
      rotateDeg: last.rotateDeg ?? 0,
    };
  }

  for (let i = 0; i < sorted.length - 1; i++) {
    const a = sorted[i];
    const b = sorted[i + 1];
    if (frame >= a.frame && frame <= b.frame) {
      const span = Math.max(1, b.frame - a.frame);
      const t = interpolate(frame, [a.frame, a.frame + span], [0, 1], {
        easing: Easing.bezier(0.16, 1, 0.3, 1),
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return {
        scale: interpolate(t, [0, 1], [a.scale ?? 1, b.scale ?? 1]),
        x: interpolate(t, [0, 1], [a.x ?? 0, b.x ?? 0]),
        y: interpolate(t, [0, 1], [a.y ?? 0, b.y ?? 0]),
        rotateDeg: interpolate(t, [0, 1], [a.rotateDeg ?? 0, b.rotateDeg ?? 0]),
      };
    }
  }
  return { scale: 1, x: 0, y: 0, rotateDeg: 0 };
}

/**
 * Keyframed virtual camera rig with cubic-bezier easing, subtle handheld drift,
 * and transient impact micro-shakes for punch-ins and stat slams.
 */
export const CameraRig: React.FC<CameraRigProps> = ({
  children,
  keyframes,
  driftAmp = 2.5,
  shakeAtFrames = [],
  shakeStrength = 7,
  kickAtFrames = [],
  kickStrength = 5,
}) => {
  const frame = useCurrentFrame();
  const cam = evalKeyframes(frame, keyframes);

  const driftX = Math.sin(frame * 0.032) * driftAmp;
  const driftY = Math.cos(frame * 0.025) * driftAmp;

  let shakeX = 0;
  let shakeY = 0;
  let kickRot = 0;
  for (const sf of shakeAtFrames) {
    const dt = frame - sf;
    if (dt >= 0 && dt <= 8) {
      const decay = Math.exp(-dt * 0.45);
      shakeX += Math.sin(dt * 2.7) * shakeStrength * decay;
      shakeY += Math.cos(dt * 3.1) * shakeStrength * decay;
    }
  }
  for (const kf of kickAtFrames) {
    const dt = frame - kf;
    if (dt >= 0 && dt <= 7) {
      const sign = dt % 2 === 0 ? 1 : -1;
      const decay = Math.exp(-dt * 0.44);
      shakeX += sign * kickStrength * 0.55 * decay;
      shakeY += sign * kickStrength * decay;
      kickRot += sign * 0.25 * decay;
    }
  }

  return (
    <AbsoluteFill
      style={{
        transform: `translate(${cam.x + driftX + shakeX}px, ${cam.y + driftY + shakeY}px) scale(${cam.scale}) rotate(${cam.rotateDeg + kickRot}deg)`,
        transformOrigin: "50% 50%",
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

export const ParallaxLayer: React.FC<{
  children: React.ReactNode;
  depth?: number;
  speedX?: number;
  speedY?: number;
}> = ({ children, depth = 0.5, speedX = 8, speedY = 6 }) => {
  const frame = useCurrentFrame();
  const dx = Math.sin(frame * 0.022) * speedX * depth;
  const dy = Math.cos(frame * 0.018) * speedY * depth;

  return (
    <AbsoluteFill style={{ transform: `translate(${dx}px, ${dy}px)` }}>
      {children}
    </AbsoluteFill>
  );
};
