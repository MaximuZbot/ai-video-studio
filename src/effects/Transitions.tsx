import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { flip } from "@remotion/transitions/flip";
import { clockWipe } from "@remotion/transitions/clock-wipe";
import { glTransition } from "@gl-transitions/remotion";
import type { TransitionPresentation } from "@remotion/transitions";

export type TransitionPreset =
  | "slide-left"
  | "slide-up"
  | "wipe-right"
  | "wipe-down"
  | "fade"
  | "flip"
  | "clock-wipe"
  | "gl-crosswarp"
  | "gl-directionalwarp"
  | "gl-crosszoom"
  | "gl-dreamy"
  | "gl-wind";

/**
 * Returns a Remotion TransitionPresentation for either Studio-safe CSS/SVG transitions
 * or GPU GLSL shader transitions from gl-transitions.
 */
export function getTransitionPresentation(
  preset: TransitionPreset,
  mode: "studio-safe" | "gl-shader" = "studio-safe",
  width = 1080,
  height = 1920
): TransitionPresentation<Record<string, unknown>> {
  if (mode === "gl-shader") {
    switch (preset) {
      case "gl-crosswarp":
      case "slide-left":
        return glTransition({ name: "CrossWarp" }) as unknown as TransitionPresentation<Record<string, unknown>>;
      case "gl-directionalwarp":
      case "wipe-right":
        return glTransition({ name: "DirectionalWarp" }) as unknown as TransitionPresentation<Record<string, unknown>>;
      case "gl-crosszoom":
      case "slide-up":
        return glTransition({ name: "CrossZoom" }) as unknown as TransitionPresentation<Record<string, unknown>>;
      case "gl-dreamy":
      case "fade":
        return glTransition({ name: "Dreamy" }) as unknown as TransitionPresentation<Record<string, unknown>>;
      case "gl-wind":
      case "wipe-down":
        return glTransition({ name: "Wind" }) as unknown as TransitionPresentation<Record<string, unknown>>;
      default:
        return glTransition({ name: "CrossWarp" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    }
  }

  switch (preset) {
    case "slide-left":
    case "gl-crosswarp":
      return slide({ direction: "from-right" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "slide-up":
    case "gl-crosszoom":
      return slide({ direction: "from-bottom" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "wipe-right":
    case "gl-directionalwarp":
      return wipe({ direction: "from-left" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "wipe-down":
    case "gl-wind":
      return wipe({ direction: "from-top" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "flip":
      return flip({ direction: "from-right" }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "clock-wipe":
      return clockWipe({ width, height }) as unknown as TransitionPresentation<Record<string, unknown>>;
    case "fade":
    case "gl-dreamy":
    default:
      return fade() as unknown as TransitionPresentation<Record<string, unknown>>;
  }
}
