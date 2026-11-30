import { Check, Circle, X } from "lucide-react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card } from "../components/Card";
import { enterUp } from "../components/motion";
import { SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { ComparisonColumn, ComparisonVisual } from "../lesson/types";
import { colors, gradients, motion } from "../theme/tokens";

const TONE = {
  negative: { color: colors.danger, Icon: X },
  neutral: { color: colors.textMuted, Icon: Circle },
  positive: { color: colors.success, Icon: Check },
} as const;

const Column: React.FC<{ column: ComparisonColumn; starts: number[]; cardStart: number }> = ({
  column,
  starts,
  cardStart,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tone = TONE[column.tone];
  const p = spring({ frame: frame - cardStart, fps, config: motion.spring, durationInFrames: 22 });
  return (
    <Card
      accent={tone.color}
      style={{
        flex: 1,
        padding: "34px 40px",
        display: "flex",
        flexDirection: "column",
        gap: 18,
        opacity: p,
        transform: `translateY(${interpolate(p, [0, 1], [40, 0])}px)`,
      }}
    >
      <div style={{ display: "flex", flexDirection: "row-reverse", alignItems: "center", gap: 18 }}>
        <div
          style={{
            width: 56,
            height: 56,
            borderRadius: "50%",
            background: `${tone.color}22`,
            border: `1px solid ${tone.color}88`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <tone.Icon size={30} color={tone.color} strokeWidth={2.4} />
        </div>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
          <UrduText variant="urduBody" style={{ paddingBlock: 0, fontWeight: 700, textAlign: "right" }}>
            {column.title.ur}
          </UrduText>
          {column.title.en ? (
            <LatinText variant="caption" color={tone.color} style={{ fontWeight: 700, fontSize: 24 }}>
              {column.title.en}
            </LatinText>
          ) : null}
        </div>
      </div>
      <div style={{ height: 1, background: colors.hairline }} />
      {column.points.map((point, i) => (
        <div
          key={`${point.ur}-${i}`}
          style={{
            ...enterUp(frame, fps, starts[i] ?? 0, 16),
            display: "flex",
            flexDirection: "row-reverse",
            alignItems: "center",
            gap: 16,
          }}
        >
          <tone.Icon size={26} color={tone.color} strokeWidth={2.4} style={{ flexShrink: 0 }} />
          <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", flex: 1 }}>
            <UrduText variant="urduCaption" style={{ paddingBlock: 0, textAlign: "right" }}>
              {point.ur}
            </UrduText>
            {point.en ? (
              <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 20 }}>
                {point.en}
              </LatinText>
            ) : null}
          </div>
        </div>
      ))}
    </Card>
  );
};

/** Two-column comparison. The right column is read first (Urdu reading order). */
export const ComparisonScene: React.FC<{ visual: ComparisonVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const right = visual.right.points.length;
  const left = visual.left.points.length;
  const total = right + left;
  const rightStarts = visual.right.points.map((_, i) => reveal.at(i, total, 0.8));
  const leftStarts = visual.left.points.map((_, i) => reveal.at(right + i, total, 0.8));
  const vs = spring({ frame: frame - 8, fps, config: motion.springSoft });

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ display: "flex", gap: 90, width: "100%", alignItems: "stretch", position: "relative" }}>
        <Column column={visual.left} starts={leftStarts} cardStart={Math.max(0, (leftStarts[0] ?? 0) - 10)} />
        <Column column={visual.right} starts={rightStarts} cardStart={0} />
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "50%",
            width: 76,
            height: 76,
            marginLeft: -38,
            marginTop: -38,
            borderRadius: "50%",
            background: gradients.accent,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${vs})`,
            boxShadow: "0 10px 40px rgba(139,92,246,0.45)",
          }}
        >
          <LatinText variant="caption" style={{ fontWeight: 800, fontSize: 24 }}>
            VS
          </LatinText>
        </div>
      </div>
    </SceneLayout>
  );
};
