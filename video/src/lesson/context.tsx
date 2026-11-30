import { createContext, useContext } from "react";
import { motion } from "../theme/tokens";
import type { RenderProps, Scene, TimelineScene } from "./types";

const LessonContext = createContext<RenderProps | null>(null);
const SceneContext = createContext<{ scene: Scene; timing: TimelineScene; index: number } | null>(
  null,
);

export const LessonProvider = LessonContext.Provider;
export const SceneProvider = SceneContext.Provider;

export const useLesson = (): RenderProps => {
  const value = useContext(LessonContext);
  if (!value) throw new Error("useLesson() must be used inside <LessonVideo>");
  return value;
};

export const useScene = () => {
  const value = useContext(SceneContext);
  if (!value) throw new Error("useScene() must be used inside a lesson scene");
  return value;
};

/**
 * Narration-aware reveal timing. Items are spread across the first part of
 * the scene's speech window, so on-screen points appear while they are
 * being talked about - with real audio this follows the narration length.
 */
export const useReveal = () => {
  const { timing } = useScene();
  const start = Math.max(10, timing.audio_start_frame);
  const speech = timing.speech_frames;
  const latest = Math.max(start, timing.duration_frames - 45); // keep last item readable

  /** Frame at which item `i` of `n` appears (spread over `spread` of the speech). */
  const at = (i: number, n: number, spread = 0.7): number => {
    if (n <= 1) return start;
    const window = Math.max(speech * spread, (n - 1) * motion.stagger * 2);
    return Math.min(latest, Math.round(start + (window * i) / (n - 1)));
  };
  /** Frame at `fraction` (0..1) of the speech window. */
  const atFraction = (fraction: number): number =>
    Math.min(latest, Math.round(start + speech * fraction));

  return { at, atFraction, start, speech, duration: timing.duration_frames };
};
