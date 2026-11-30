import { CircleCheck } from "lucide-react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { AccentLine } from "../components/AccentLine";
import { enterUp } from "../components/motion";
import { LatinText, UrduText } from "../components/Text";
import { useLesson, useReveal } from "../lesson/context";
import { type IntroVisual, pad2, parseLessonId } from "../lesson/types";
import { colors } from "../theme/tokens";

/** Lesson title screen: episode label, bilingual headline, learning objectives. */
export const IntroScene: React.FC<{ visual: IntroVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { lesson } = useLesson();
  const reveal = useReveal();
  const { season, episode } = parseLessonId(lesson.lesson_id);
  const objectives = lesson.learning_objectives.slice(0, 3);

  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", padding: "0 160px" }}>
      <div style={enterUp(frame, fps, 0, 20)}>
        <LatinText variant="overline" color={colors.cyan}>
          Season {pad2(season)} · Episode {pad2(episode)}
        </LatinText>
      </div>
      <div style={{ ...enterUp(frame, fps, 6, 36), marginTop: 18 }}>
        <UrduText variant="urduDisplay">{visual.headline.ur}</UrduText>
      </div>
      {visual.headline.en ? (
        <div style={enterUp(frame, fps, 12, 24)}>
          <LatinText variant="h2" color={colors.textMuted} style={{ fontWeight: 600 }}>
            {visual.headline.en}
          </LatinText>
        </div>
      ) : null}
      <div style={{ height: 34 }} />
      <AccentLine width={640} delay={16} />
      {visual.subheadline ? (
        <div style={{ ...enterUp(frame, fps, 22, 18), marginTop: 14 }}>
          <UrduText variant="urduCaption" color={colors.textMuted}>
            {visual.subheadline.ur}
          </UrduText>
        </div>
      ) : null}

      <div
        dir="rtl"
        style={{
          display: "flex",
          gap: 22,
          marginTop: 46,
          flexWrap: "wrap",
          justifyContent: "center",
        }}
      >
        {objectives.map((obj, i) => {
          const start = Math.max(reveal.atFraction(0.35), 30) + i * 10;
          return (
            <div
              key={obj.ur}
              style={{
                ...enterUp(frame, fps, start, 18),
                display: "flex",
                alignItems: "center",
                gap: 14,
                padding: "6px 26px",
                borderRadius: 999,
                background: colors.surfaceStrong,
                border: `1px solid ${colors.hairline}`,
              }}
            >
              <CircleCheck size={28} color={colors.success} strokeWidth={2} />
              <UrduText variant="urduCaption" style={{ fontSize: 30, paddingBlock: 0 }}>
                {obj.ur}
              </UrduText>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
