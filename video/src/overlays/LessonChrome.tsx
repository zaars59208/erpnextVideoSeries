import { interpolate, useCurrentFrame } from "remotion";
import { WebPenterLogo } from "../brand/Logos";
import { LatinText, UrduText } from "../components/Text";
import { useLesson } from "../lesson/context";
import { pad2, parseLessonId, type TemplateName } from "../lesson/types";
import { colors, gradients, layout } from "../theme/tokens";

/** Scenes that are full-screen title cards and get no header. */
const NO_HEADER: ReadonlySet<TemplateName> = new Set(["intro", "outro", "chapter"]);

const useCurrent = () => {
  const frame = useCurrentFrame();
  const { lesson, timeline } = useLesson();
  const index = timeline.scenes.findIndex(
    (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames,
  );
  const timing = index >= 0 ? timeline.scenes[index] : undefined;
  const scene = index >= 0 ? lesson.scenes[index] : undefined;
  return { frame, timing, scene };
};

/** Top bar: episode badge + lesson title (left) and the WebPenter corner bug (right). */
export const LessonHeader: React.FC = () => {
  const { frame, timing, scene } = useCurrent();
  const { lesson } = useLesson();
  if (!timing || !scene || NO_HEADER.has(scene.visual.template)) return null;
  const local = frame - timing.start_frame;
  const o = interpolate(local, [0, 12, timing.duration_frames - 10, timing.duration_frames], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const { season, episode } = parseLessonId(lesson.lesson_id);
  return (
    <div
      style={{
        position: "absolute",
        top: 34,
        left: layout.safeX,
        right: layout.safeX,
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        opacity: o,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
        <div
          style={{
            padding: "4px 14px",
            borderRadius: 8,
            background: gradients.accent,
            fontFamily: "Inter, sans-serif",
            fontWeight: 800,
            fontSize: 20,
            color: colors.text,
            letterSpacing: 1,
          }}
        >
          S{pad2(season)} · E{pad2(episode)}
        </div>
        <UrduText variant="urduCaption" color={colors.textMuted} style={{ fontSize: 26, paddingBlock: 0 }}>
          {lesson.title.ur}
        </UrduText>
      </div>
      <div style={{ opacity: 0.92 }}>
        <WebPenterLogo size={46} />
      </div>
    </div>
  );
};

/** Bottom progress bar with chapter ticks and the current chapter name. */
export const ProgressIndicator: React.FC = () => {
  const frame = useCurrentFrame();
  const { timeline, burn_subtitles } = useLesson();
  const start = timeline.opener_frames;
  const total = timeline.total_frames - start;
  if (frame < start || total <= 0) return null;
  const p = Math.min(1, (frame - start) / total);
  const fps = timeline.fps;
  const chapters = timeline.chapters;
  const current = [...chapters].reverse().find((c) => frame / fps >= c.start_s);
  const fadeIn = interpolate(frame - start, [0, 20], [0, 1], { extrapolateRight: "clamp" });
  const barY = layout.height - 6;
  return (
    <div style={{ position: "absolute", inset: 0, opacity: fadeIn, pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: barY, height: 6, background: "rgba(255,255,255,0.08)" }} />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: barY,
          height: 6,
          width: `${p * 100}%`,
          background: gradients.accent,
          boxShadow: `0 0 16px ${colors.cyan}`,
        }}
      />
      {chapters.slice(1).map((c) => (
        <div
          key={c.start_s}
          style={{
            position: "absolute",
            top: barY,
            height: 6,
            width: 3,
            left: `${((c.start_s * fps - start) / total) * 100}%`,
            background: colors.navy950,
          }}
        />
      ))}
      {current && !burn_subtitles ? (
        <div style={{ position: "absolute", left: layout.safeX, bottom: 22 }}>
          <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 18, letterSpacing: 1 }}>
            {current.title.split(" | ").pop()}
          </LatinText>
        </div>
      ) : null}
    </div>
  );
};
