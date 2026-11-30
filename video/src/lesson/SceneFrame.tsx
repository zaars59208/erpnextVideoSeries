import type { ReactNode } from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { motion } from "../theme/tokens";
import type { Transition } from "./types";

const ENTER_FRAMES = 20;
const EXIT_FRAMES = 10;

/** Applies the scene's entrance transition and a short exit fade. */
export const SceneFrame: React.FC<{
  transition: Transition;
  durationInFrames: number;
  exit: boolean;
  children: ReactNode;
}> = ({ transition, durationInFrames, exit, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p =
    transition === "none"
      ? 1
      : spring({ frame, fps, config: motion.spring, durationInFrames: ENTER_FRAMES });
  const out = exit
    ? interpolate(frame, [durationInFrames - EXIT_FRAMES, durationInFrames], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 1;

  let transform = "none";
  let clipPath: string | undefined;
  let opacity = p;
  switch (transition) {
    case "slide_left":
      transform = `translateX(${(1 - p) * 140}px)`;
      break;
    case "slide_up":
      transform = `translateY(${(1 - p) * 90}px)`;
      break;
    case "scale":
      transform = `scale(${0.93 + 0.07 * p})`;
      break;
    case "wipe":
      // Reveals right-to-left, following Urdu reading direction.
      clipPath = `inset(0 0 0 ${(1 - p) * 100}%)`;
      opacity = 1;
      break;
    case "none":
    case "fade":
      break;
  }
  return (
    <AbsoluteFill style={{ opacity: opacity * out, transform, clipPath }}>{children}</AbsoluteFill>
  );
};
