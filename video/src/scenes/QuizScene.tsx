import { Check, Lightbulb } from "lucide-react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card, Pill } from "../components/Card";
import { enterUp } from "../components/motion";
import { SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useLesson, useReveal } from "../lesson/context";
import type { QuizVisual } from "../lesson/types";
import { colors, fonts, motion } from "../theme/tokens";

const LETTERS = ["A", "B", "C", "D"] as const;

/** Countdown ring that empties until the answer is revealed. */
const Countdown: React.FC<{ from: number; to: number }> = ({ from, to }) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [from, to], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const c = 2 * Math.PI * 34;
  return (
    <svg width={84} height={84} viewBox="0 0 84 84">
      <circle cx={42} cy={42} r={34} fill="none" stroke={colors.hairline} strokeWidth={6} />
      <circle
        cx={42}
        cy={42}
        r={34}
        fill="none"
        stroke={p > 0 ? colors.cyan : colors.success}
        strokeWidth={6}
        strokeLinecap="round"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - p)}
        transform="rotate(-90 42 42)"
      />
      <text x={42} y={51} textAnchor="middle" fill={colors.text} style={{ fontFamily: fonts.latin, fontWeight: 800, fontSize: 26 }}>
        {p > 0 ? Math.ceil(p * ((to - from) / 30)) : "✓"}
      </text>
    </svg>
  );
};

export const QuizScene: React.FC<{ visual: QuizVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { lesson } = useLesson();
  const reveal = useReveal();
  const q = lesson.quiz[visual.question_index];
  if (!q) throw new Error(`Quiz question ${visual.question_index} missing`);

  const n = q.options.length;
  const optionStarts = q.options.map((_, i) => reveal.at(i, n, 0.35) + 14);
  const revealAt = visual.reveal_answer ? reveal.atFraction(0.78) : Number.POSITIVE_INFINITY;
  const revealed = frame >= revealAt;
  const rp = spring({ frame: frame - revealAt, fps, config: motion.springSoft });

  return (
    <SceneLayout heading={null}>
      <div style={{ display: "flex", flexDirection: "column", width: "100%", gap: 26 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          {visual.reveal_answer ? <Countdown from={optionStarts[n - 1] ?? 0} to={revealAt} /> : <div />}
          <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 14, maxWidth: 1400 }}>
            <div style={enterUp(frame, fps, 0, 16)}>
              <Pill>Quiz · سوال</Pill>
            </div>
            <div style={enterUp(frame, fps, 4, 24)}>
              <UrduText variant="urduH1" style={{ textAlign: "right", fontSize: 58, paddingBlock: 0 }}>
                {q.question.ur}
              </UrduText>
            </div>
            {q.question.en ? (
              <div style={enterUp(frame, fps, 8, 16)}>
                <LatinText variant="caption" color={colors.textMuted}>
                  {q.question.en}
                </LatinText>
              </div>
            ) : null}
          </div>
        </div>

        <div dir="rtl" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22 }}>
          {q.options.map((opt, i) => {
            const correct = i === q.correct_index;
            const start = optionStarts[i] ?? 0;
            const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 18 });
            const accent = revealed && correct ? colors.success : null;
            return (
              <Card
                key={`${opt.ur}-${i}`}
                accent={accent}
                glow={revealed && correct}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 22,
                  padding: "14px 28px",
                  opacity: p * (revealed && !correct ? interpolate(rp, [0, 1], [1, 0.4]) : 1),
                  transform: `translateY(${interpolate(p, [0, 1], [20, 0])}px) scale(${revealed && correct ? 1 + 0.03 * rp : 1})`,
                  background: revealed && correct ? `${colors.success}1C` : colors.surface,
                }}
              >
                <div
                  style={{
                    width: 54,
                    height: 54,
                    borderRadius: 14,
                    flexShrink: 0,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    background: revealed && correct ? colors.success : colors.surfaceStrong,
                    color: revealed && correct ? colors.navy950 : colors.text,
                    fontFamily: fonts.latin,
                    fontWeight: 800,
                    fontSize: 26,
                  }}
                >
                  {revealed && correct ? <Check size={30} strokeWidth={3} /> : LETTERS[i]}
                </div>
                <div style={{ display: "flex", flexDirection: "column", flex: 1 }}>
                  <UrduText variant="urduCaption" style={{ textAlign: "right", paddingBlock: 0 }}>
                    {opt.ur}
                  </UrduText>
                  {opt.en ? (
                    <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 22, textAlign: "right" }}>
                      {opt.en}
                    </LatinText>
                  ) : null}
                </div>
              </Card>
            );
          })}
        </div>

        {revealed ? (
          <Card
            accent={colors.warning}
            style={{
              display: "flex",
              flexDirection: "row-reverse",
              alignItems: "center",
              gap: 20,
              padding: "12px 30px",
              opacity: rp,
              transform: `translateY(${interpolate(rp, [0, 1], [24, 0])}px)`,
            }}
          >
            <Lightbulb size={36} color={colors.warning} />
            <UrduText variant="urduCaption" style={{ textAlign: "right", paddingBlock: 0, flex: 1, fontSize: 30 }}>
              {q.explanation}
            </UrduText>
          </Card>
        ) : null}
      </div>
    </SceneLayout>
  );
};
