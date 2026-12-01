import React from "react";
import { Composition } from "remotion";
import { DemoReel } from "./DemoComposition";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="DemoReel"
      component={DemoReel}
      durationInFrames={150}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        title: "AI Video Studio",
        subtitle: "Remotion + GLSL Transitions + FFmpeg Audio DSP",
        lutPreset: "warm_editorial",
        grainOpacity: 0.035,
        showSafeZones: false,
      }}
    />
  );
};
