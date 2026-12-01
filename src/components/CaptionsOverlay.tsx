import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { createTikTokStyleCaptions, type Caption } from "@remotion/captions";

type CaptionsOverlayProps = {
  captions: Caption[];
  bottomPx?: number;
  highlightColor?: string;
};

export const CaptionsOverlay: React.FC<CaptionsOverlayProps> = ({
  captions,
  bottomPx = 375,
  highlightColor = "#F3B728",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTimeMs = (frame / fps) * 1000;

  const { pages } = useMemo(
    () =>
      createTikTokStyleCaptions({
        captions,
        combineTokensWithinMilliseconds: 950,
      }),
    [captions]
  );

  const activePage = pages.find(
    (p) =>
      currentTimeMs >= p.startMs &&
      currentTimeMs <= p.startMs + p.durationMs
  );

  if (!activePage) {
    return null;
  }

  const pageStartFrame = (activePage.startMs / 1000) * fps;
  const enterProg = spring({
    frame: Math.max(0, frame - pageStartFrame),
    fps,
    config: { damping: 16, stiffness: 220, mass: 0.7 },
  });
  const popScale = interpolate(enterProg, [0, 1], [0.92, 1.0]);
  const popOpacity = interpolate(frame - pageStartFrame, [0, 3], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: bottomPx,
        paddingLeft: 80,
        paddingRight: 80,
      }}
    >
      <div
        style={{
          opacity: popOpacity,
          transform: `scale(${popScale})`,
          backgroundColor: "rgba(30, 23, 21, 0.90)",
          border: "2px solid rgba(243, 183, 40, 0.45)",
          borderRadius: 16,
          padding: "12px 26px",
          boxShadow: "0 10px 26px rgba(0, 0, 0, 0.35)",
          textAlign: "center",
          maxWidth: 860,
        }}
      >
        <div
          style={{
            fontFamily: "'Montserrat', 'Inter', sans-serif",
            fontWeight: 700,
            fontSize: 44,
            lineHeight: 1.22,
            letterSpacing: "0.01em",
          }}
        >
          {activePage.tokens.map((token, idx) => {
            const isActive =
              currentTimeMs >= token.fromMs && currentTimeMs <= token.toMs;
            return (
              <span
                key={`${token.fromMs}-${idx}`}
                style={{
                  color: isActive ? highlightColor : "#FAF7F2",
                  display: "inline-block",
                  whiteSpace: "pre",
                  transform: isActive ? "scale(1.06)" : "scale(1)",
                }}
              >
                {token.text}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
