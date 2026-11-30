import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card } from "../components/Card";
import { SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { SummaryVisual } from "../lesson/types";
import { colors, motion } from "../theme/tokens";

/** A check mark that draws itself inside a circle. */
const DrawnCheck: React.FC<{ start: number; size?: number }> = ({ start, size = 54 }) => {
  const frame = useCurrentFrame();
  const circle = interpolate(frame - start, [0, 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const tick = interpolate(frame - start, [10, 22], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const c = 2 * Math.PI * 24;
  return (
    <svg width={size} height={size} viewBox="0 0 54 54" style={{ flexShrink: 0 }}>
      <circle cx="27" cy="27" r="24" fill={`${colors.success}1A`} stroke={`${colors.success}33`} strokeWidth="2" />
      <circle
        cx="27"
        cy="27"
        r="24"
        fill="none"
        stroke={colors.success}
        strokeWidth="3"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - circle)}
        transform="rotate(-90 27 27)"
        strokeLinecap="round"
      />
      <path
        d="M16 28 L24 36 L39 20"
        fill="none"
        stroke={colors.success}
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray="34"
        strokeDashoffset={34 * (1 - tick)}
      />
    </svg>
  );
};

export const SummaryScene: React.FC<{ visual: SummaryVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const n = visual.points.length;
  const twoColumns = n > 4;

  return (
    <SceneLayout heading={visual.heading}>
      <div
        dir="rtl"
        style={{
          display: "grid",
          gridTemplateColumns: twoColumns ? "1fr 1fr" : "1fr",
          gap: 22,
          width: "100%",
          alignContent: "center",
        }}
      >
        {visual.points.map((point, i) => {
          const start = reveal.at(i, n, 0.8);
          const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 20 });
          return (
            <Card
              key={`${point.ur}-${i}`}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 26,
                padding: "18px 34px",
                opacity: p,
                transform: `translateY(${interpolate(p, [0, 1], [24, 0])}px)`,
              }}
            >
              <DrawnCheck start={start + 4} />
              <div style={{ display: "flex", flexDirection: "column", flex: 1 }}>
                <UrduText variant="urduBody" style={{ textAlign: "right", paddingBlock: 0, fontSize: 40 }}>
                  {point.ur}
                </UrduText>
                {point.en ? (
                  <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 22, textAlign: "right" }}>
                    {point.en}
                  </LatinText>
                ) : null}
              </div>
            </Card>
          );
        })}
      </div>
    </SceneLayout>
  );
};
