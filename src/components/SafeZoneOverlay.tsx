import React from "react";
import { AbsoluteFill } from "remotion";

/**
 * Toggleable Reels / YouTube Shorts / TikTok safe-zone overlay for interactive QA in Studio.
 */
export const SafeZoneOverlay: React.FC<{ visible?: boolean }> = ({
  visible = false,
}) => {
  if (!visible) {
    return null;
  }

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {/* Top unsafe bar (status bar / header) */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 220,
          backgroundColor: "rgba(220, 38, 38, 0.18)",
          borderBottom: "2px dashed rgba(239, 68, 68, 0.9)",
          display: "flex",
          alignItems: "flex-end",
          padding: 12,
          color: "#fff",
          fontFamily: "monospace",
          fontSize: 20,
        }}
      >
        TOP UNSAFE ZONE (220px)
      </div>

      {/* Right interaction rail */}
      <div
        style={{
          position: "absolute",
          top: 760,
          right: 0,
          width: 150,
          bottom: 360,
          backgroundColor: "rgba(234, 179, 8, 0.16)",
          borderLeft: "2px dashed rgba(250, 204, 21, 0.9)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          writingMode: "vertical-rl",
          color: "#fff",
          fontFamily: "monospace",
          fontSize: 18,
        }}
      >
        LIKE / COMMENT RAIL
      </div>

      {/* Bottom caption / username unsafe bar */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 360,
          backgroundColor: "rgba(220, 38, 38, 0.18)",
          borderTop: "2px dashed rgba(239, 68, 68, 0.9)",
          display: "flex",
          alignItems: "flex-start",
          padding: 12,
          color: "#fff",
          fontFamily: "monospace",
          fontSize: 20,
        }}
      >
        BOTTOM REELS UI UNSAFE ZONE (360px)
      </div>
    </AbsoluteFill>
  );
};
