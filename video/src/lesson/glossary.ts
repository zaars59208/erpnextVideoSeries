import type { Lesson, Timeline } from "../generated/render-props";

export type LowerThirdPlan = {
  sceneIndex: number;
  from: number; // frame offset inside the scene
  durationInFrames: number;
  term: string;
  explanation: string;
};

const SKIP_TEMPLATES = new Set(["intro", "outro", "chapter", "quiz"]);
const SHOW_FRAMES = 150; // 5 s at 30 fps
const GAP_FRAMES = 12;
const START_DELAY = 20;
const TAIL = 12;

const escapeRegExp = (s: string): string => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Whole-term match: "ERP" must not match inside "ERPNext". */
export const mentionsTerm = (text: string, term: string): boolean =>
  new RegExp(`(?<![A-Za-z0-9])${escapeRegExp(term)}(?![A-Za-z0-9])`, "i").test(text);

/**
 * Each glossary term gets a lower third in the first content scene whose
 * narration mentions it. Terms that first appear in the same scene are shown
 * one after another; a term is skipped if the scene is too short for it.
 */
export const planLowerThirds = (lesson: Lesson, timeline: Timeline): LowerThirdPlan[] => {
  const plans: LowerThirdPlan[] = [];
  const pending = [...lesson.glossary];
  lesson.scenes.forEach((scene, sceneIndex) => {
    if (SKIP_TEMPLATES.has(scene.visual.template)) return;
    const timing = timeline.scenes[sceneIndex];
    if (!timing) return;
    const text = scene.narration.text;
    let cursor = timing.audio_start_frame + START_DELAY;
    for (let i = 0; i < pending.length; ) {
      const term = pending[i];
      if (term && mentionsTerm(text, term.term)) {
        const room = timing.duration_frames - TAIL - cursor;
        if (room >= 90) {
          const duration = Math.min(SHOW_FRAMES, room);
          plans.push({ sceneIndex, from: cursor, durationInFrames: duration, term: term.term, explanation: term.explanation_ur });
          cursor += duration + GAP_FRAMES;
        }
        pending.splice(i, 1);
      } else {
        i += 1;
      }
    }
  });
  return plans;
};
