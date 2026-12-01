import React from "react";
import { AbsoluteFill } from "remotion";
import { SpringPop } from "./components/MotionPrimitives";
import { FilmFinish, getGradeFilter, type LutPreset } from "./effects/FilmFinish";
import { SafeZoneOverlay } from "./components/SafeZoneOverlay";

export type DemoReelProps = {
  title: string;
  subtitle: string;
  lutPreset: LutPreset;
  grainOpacity: number;
  showSafeZones: boolean;
};

export const DemoReel: React.FC<DemoReelProps> = ({
  title,
  subtitle,
  lutPreset,
  grainOpacity,
  showSafeZones,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#121318",
        color: "#f8f4ec",
        justifyContent: "center",
        alignItems: "center",
        padding: 72,
        filter: getGradeFilter(lutPreset),
      }}
    >
      <SpringPop delayFrames={4} fromY={48} style={{ textAlign: "center" }}>
        <h1 style={{ fontSize: 84, fontWeight: 800, margin: 0, lineHeight: 1.08 }}>
          {title}
        </h1>
      </SpringPop>
      <SpringPop delayFrames={14} fromY={28} style={{ textAlign: "center", marginTop: 28 }}>
        <p style={{ fontSize: 36, opacity: 0.82, margin: 0 }}>{subtitle}</p>
      </SpringPop>
      <FilmFinish grainOpacity={grainOpacity} />
      {showSafeZones && <SafeZoneOverlay visible />}
    </AbsoluteFill>
  );
};
