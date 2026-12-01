import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

type BlackCardBeatProps = {
  startFrame: number;
  endFrame: number;
  kicker?: string;
  headline: string;
  accentWord?: string;
  accentColor?: string;
};

/**
 * Full-bleed dark editorial beat-reset card (inspired by Dangerous Writer / Michael Reeves)
 * that snaps in for 0.7s-1.2s on high-impact narrative turns.
 */
export const BlackCardBeat: React.FC<BlackCardBeatProps> = ({
  startFrame,
  endFrame,
  kicker,
  headline,
  accentWord,
  accentColor = "#F3B728",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (frame < startFrame || frame > endFrame) {
    return null;
  }

  const local = frame - startFrame;
  const slam = spring({
    frame: local,
    fps,
    config: { damping: 14, stiffness: 240, mass: 0.7 },
  });
  const scale = interpolate(slam, [0, 1], [1.14, 1.0]);
  const words = headline.split(" ");

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#14110F",
        justifyContent: "center",
        alignItems: "center",
        padding: "0 90px",
        zIndex: 20,
      }}
    >
      {/* Subtle dark editorial grid/radial glow */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(circle at 50% 48%, rgba(243,183,40,0.10) 0%, rgba(20,17,15,0) 68%)",
        }}
      />

      <div
        style={{
          position: "relative",
          textAlign: "center",
          transform: `scale(${scale})`,
        }}
      >
        {kicker && (
          <div
            style={{
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 700,
              fontSize: 34,
              letterSpacing: "0.18em",
              color: "#B8ADA0",
              textTransform: "uppercase",
              marginBottom: 22,
            }}
          >
            {kicker}
          </div>
        )}

        <div
          style={{
            fontFamily: "'BebasNeue', 'Montserrat', sans-serif",
            fontSize: 122,
            lineHeight: 0.98,
            letterSpacing: "0.02em",
            color: "#FAF7F2",
          }}
        >
          {words.map((word, i) => {
            const wordPop = spring({
              frame: Math.max(0, local - i * 3),
              fps,
              config: { damping: 14, stiffness: 220 },
            });
            const isAccent =
              accentWord &&
              word.toLowerCase().includes(accentWord.toLowerCase());
            return (
              <span
                key={`${word}-${i}`}
                style={{
                  display: "inline-block",
                  marginRight: 22,
                  opacity: interpolate(local - i * 3, [0, 3], [0, 1], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  }),
                  transform: `translateY(${interpolate(wordPop, [0, 1], [24, 0])}px)`,
                  color: isAccent ? accentColor : "#FAF7F2",
                }}
              >
                {word}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
