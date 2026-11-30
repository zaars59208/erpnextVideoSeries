import { interpolate, spring } from "remotion";
import { motion } from "../theme/tokens";

/** Fade + rise entrance driven by a smooth spring; returns CSS styles. */
export const enterUp = (frame: number, fps: number, delay = 0, distance = 40) => {
  const p = spring({ frame: frame - delay, fps, config: motion.spring, durationInFrames: motion.enterFrames + 8 });
  return {
    opacity: p,
    transform: `translateY(${interpolate(p, [0, 1], [distance, 0])}px)`,
  } as const;
};

/** Linear fade-out over `frames`, ending at `end`. */
export const fadeOut = (frame: number, end: number, frames: number = motion.exitFrames) =>
  interpolate(frame, [end - frames, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
