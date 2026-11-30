import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedArrow, type Point } from "../components/AnimatedArrow";
import { Card } from "../components/Card";
import { AnimatedIcon } from "../components/Icon";
import { BODY_HEIGHT, BODY_WIDTH, SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { WorkflowVisual } from "../lesson/types";
import { colors, motion } from "../theme/tokens";

const GAP = 64;
const CARD_H = 250;
const ROW_GAP = 90;

type Box = { x: number; y: number; w: number; h: number };

/** Lays steps out right-to-left (Urdu reading order), wrapping to a 2nd row after 6. */
export const workflowLayout = (n: number, width = BODY_WIDTH, height = BODY_HEIGHT): Box[] => {
  const perRow = n <= 6 ? n : Math.ceil(n / 2);
  const rows = Math.ceil(n / perRow);
  const w = Math.min(270, (width - GAP * (perRow - 1)) / perRow);
  const h = rows === 1 ? CARD_H : 210;
  const totalW = perRow * w + (perRow - 1) * GAP;
  const totalH = rows * h + (rows - 1) * ROW_GAP;
  const x0 = (width - totalW) / 2;
  const y0 = (height - totalH) / 2;
  return Array.from({ length: n }, (_, i) => {
    const row = Math.floor(i / perRow);
    const col = i % perRow;
    return { x: x0 + (perRow - 1 - col) * (w + GAP), y: y0 + row * (h + ROW_GAP), w, h };
  });
};

const connector = (a: Box, b: Box): Point[] => {
  if (Math.abs(a.y - b.y) < 1) {
    const cy = a.y + a.h / 2;
    return [
      [a.x - 6, cy],
      [b.x + b.w + 8, cy],
    ];
  }
  // Row change: down from the end of row 1, across, and into the start of row 2.
  const midY = a.y + a.h + ROW_GAP / 2;
  return [
    [a.x + a.w / 2, a.y + a.h + 6],
    [a.x + a.w / 2, midY],
    [b.x + b.w / 2, midY],
    [b.x + b.w / 2, b.y - 8],
  ];
};

export const WorkflowScene: React.FC<{ visual: WorkflowVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const n = visual.steps.length;
  const boxes = workflowLayout(n);
  const starts = visual.steps.map((_, i) => reveal.at(i, n, 0.85));
  const active = starts.reduce((acc, s, i) => (frame >= s ? i : acc), -1);

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ position: "relative", width: BODY_WIDTH, height: BODY_HEIGHT }}>
        <svg width={BODY_WIDTH} height={BODY_HEIGHT} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          {boxes.slice(1).map((box, j) => {
            const from = boxes[j] as Box;
            const target = starts[j + 1] ?? 0;
            const progress = interpolate(frame, [target - 16, target], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            return <AnimatedArrow key={`arrow-${j}`} points={connector(from, box)} progress={progress} />;
          })}
        </svg>
        {visual.steps.map((step, i) => {
          const box = boxes[i] as Box;
          const start = starts[i] ?? 0;
          const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 20 });
          const isActive = i === active;
          return (
            <Card
              key={step.id}
              accent={isActive ? colors.cyan : i < active ? `${colors.cyan}` : null}
              glow={isActive}
              style={{
                position: "absolute",
                left: box.x,
                top: box.y,
                width: box.w,
                height: box.h,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: 8,
                padding: "16px 12px",
                opacity: p,
                transform: `translateY(${interpolate(p, [0, 1], [30, 0])}px) scale(${isActive ? 1.04 : 1})`,
              }}
            >
              <div
                style={{
                  position: "absolute",
                  top: 14,
                  right: 16,
                  width: 34,
                  height: 34,
                  borderRadius: "50%",
                  background: isActive ? colors.cyan : colors.surfaceStrong,
                  color: isActive ? colors.navy900 : colors.textMuted,
                  fontFamily: "Inter, sans-serif",
                  fontWeight: 800,
                  fontSize: 18,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {i + 1}
              </div>
              <AnimatedIcon name={step.icon} size={70} delay={start} active={isActive} />
              <UrduText variant="urduCaption" style={{ paddingBlock: 0, fontSize: 32 }}>
                {step.label.ur}
              </UrduText>
              <LatinText
                variant="caption"
                color={isActive ? colors.cyan : colors.textMuted}
                style={{ fontSize: 21, fontWeight: 700, textAlign: "center" }}
              >
                {step.doctype ?? step.label.en ?? ""}
              </LatinText>
            </Card>
          );
        })}
      </div>
    </SceneLayout>
  );
};
