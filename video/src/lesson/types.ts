/**
 * Convenience re-exports of the generated contract (src/generated is
 * produced from schemas/render-props.schema.json - never edit it by hand).
 */
import type { RenderProps, Visual } from "../generated/render-props";

export type {
  BilingualText,
  BulletListVisual,
  BusinessExampleVisual,
  ChapterVisual,
  Chart,
  CodeVisual,
  ComparisonColumn,
  ComparisonVisual,
  DashboardVisual,
  DiagramVisual,
  IconName,
  IntroVisual,
  Lesson,
  OutroVisual,
  QuizVisual,
  RenderProps,
  Scene,
  ScreenRecordingVisual,
  SummaryVisual,
  TimelineScene,
  TitleVisual,
  Transition,
  Visual,
  WorkflowVisual,
} from "../generated/render-props";

/** Remotion requires composition props to be indexable. */
export type LessonProps = RenderProps & Record<string, unknown>;

export type TemplateName = Visual["template"];

/** "S02E01" -> { season: 2, episode: 1 } */
export const parseLessonId = (id: string): { season: number; episode: number } => {
  const m = /^S(\d{2})E(\d{2})$/.exec(id);
  if (!m) throw new Error(`Invalid lesson id ${id}`);
  return { season: Number(m[1]), episode: Number(m[2]) };
};

export const pad2 = (n: number) => String(n).padStart(2, "0");
