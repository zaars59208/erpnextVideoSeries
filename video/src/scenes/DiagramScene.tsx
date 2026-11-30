import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedArrow, type Point } from "../components/AnimatedArrow";
import { Card } from "../components/Card";
import { AnimatedIcon } from "../components/Icon";
import { BODY_HEIGHT, BODY_WIDTH, SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { DiagramVisual } from "../lesson/types";
import { colors, motion } from "../theme/tokens";

type Box = { cx: number; cy: number; w: number; h: number };

// Nominal sizes used for placement and arrow end points. Cards size to their
// content (labels never wrap), centred on the nominal box.
const NODE_W = 300;
const NODE_H = 112;
const HUB_W = 340;
const HUB_H = 132;

export const diagramLayout = (
  layout: DiagramVisual["layout"],
  n: number,
  width = BODY_WIDTH,
  height = BODY_HEIGHT,
): Box[] => {
  if (layout === "hub") {
    const k = n - 1;
    return Array.from({ length: n }, (_, i) => {
      if (i === 0) return { cx: width / 2, cy: height / 2, w: HUB_W, h: HUB_H };
      const angle = -Math.PI / 2 + (2 * Math.PI * (i - 1)) / k;
      return {
        cx: width / 2 + Math.cos(angle) * width * 0.34,
        cy: height / 2 + Math.sin(angle) * height * 0.39,
        w: NODE_W,
        h: NODE_H,
      };
    });
  }
  if (layout === "hierarchy") {
    const k = n - 1;
    const spacing = width / Math.max(k, 1);
    return Array.from({ length: n }, (_, i) =>
      i === 0
        ? { cx: width / 2, cy: HUB_H / 2 + 20, w: HUB_W, h: HUB_H }
        : // Children are placed right-to-left in Urdu reading order.
          { cx: width - spacing * (i - 0.5), cy: height - NODE_H / 2 - 20, w: NODE_W, h: NODE_H },
    );
  }
  const cols = Math.min(4, Math.ceil(Math.sqrt(n)));
  const rows = Math.ceil(n / cols);
  return Array.from({ length: n }, (_, i) => ({
    cx: width - (width / cols) * ((i % cols) + 0.5),
    cy: (height / rows) * (Math.floor(i / cols) + 0.5),
    w: NODE_W,
    h: NODE_H,
  }));
};

/** Point where the segment from a's centre towards b leaves a's rectangle. */
const exitPoint = (a: Box, b: Box, pad = 18): Point => {
  const dx = b.cx - a.cx;
  const dy = b.cy - a.cy;
  const tx = dx === 0 ? Number.POSITIVE_INFINITY : (a.w / 2 + pad) / Math.abs(dx);
  const ty = dy === 0 ? Number.POSITIVE_INFINITY : (a.h / 2 + pad) / Math.abs(dy);
  const t = Math.min(tx, ty);
  return [a.cx + dx * t, a.cy + dy * t];
};

export const DiagramScene: React.FC<{ visual: DiagramVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const n = visual.nodes.length;
  const boxes = diagramLayout(visual.layout, n);
  const index = new Map(visual.nodes.map((node, i) => [node.id, i]));
  const starts = visual.nodes.map((_, i) => reveal.at(i, n, 0.8));

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ position: "relative", width: BODY_WIDTH, height: BODY_HEIGHT }}>
        <svg width={BODY_WIDTH} height={BODY_HEIGHT} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          {visual.edges.map((edge) => {
            const si = index.get(edge.source) ?? 0;
            const ti = index.get(edge.target) ?? 0;
            const a = boxes[si] as Box;
            const b = boxes[ti] as Box;
            const at = Math.max(starts[si] ?? 0, starts[ti] ?? 0);
            const progress = interpolate(frame, [at - 14, at + 4], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            return (
              <AnimatedArrow
                key={`${edge.source}-${edge.target}`}
                points={[exitPoint(a, b), exitPoint(b, a, 14)]}
                progress={progress}
                color={colors.violet}
              />
            );
          })}
        </svg>
        {visual.edges
          .filter((e) => e.label)
          .map((edge) => {
            const a = boxes[index.get(edge.source) ?? 0] as Box;
            const b = boxes[index.get(edge.target) ?? 0] as Box;
            const at = Math.max(starts[index.get(edge.target) ?? 0] ?? 0, 0) + 6;
            const p = interpolate(frame, [at, at + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            return (
              <div
                key={`label-${edge.source}-${edge.target}`}
                style={{
                  position: "absolute",
                  left: (a.cx + b.cx) / 2,
                  top: (a.cy + b.cy) / 2,
                  transform: "translate(-50%, -50%)",
                  opacity: p,
                  background: colors.navy800,
                  border: `1px solid ${colors.hairline}`,
                  borderRadius: 999,
                  padding: "0 16px",
                }}
              >
                <UrduText variant="urduCaption" style={{ fontSize: 24, paddingBlock: 0 }}>
                  {edge.label?.ur ?? ""}
                </UrduText>
              </div>
            );
          })}
        {visual.nodes.map((node, i) => {
          const box = boxes[i] as Box;
          const start = starts[i] ?? 0;
          const p = spring({ frame: frame - start, fps, config: motion.springSoft });
          const isHub = i === 0 && visual.layout !== "grid";
          const accent = isHub ? colors.violet : null;
          return (
            <Card
              key={node.id}
              accent={accent}
              glow={isHub}
              style={{
                position: "absolute",
                left: box.cx,
                top: box.cy,
                minWidth: box.w,
                minHeight: box.h,
                whiteSpace: "nowrap",
                display: "flex",
                flexDirection: "row-reverse",
                alignItems: "center",
                gap: 16,
                padding: "6px 22px",
                background: isHub ? `${colors.violet}22` : colors.navy800,
                opacity: p,
                transform: `translate(-50%, -50%) scale(${interpolate(p, [0, 1], [0.8, 1])})`,
              }}
            >
              <AnimatedIcon name={node.icon} size={isHub ? 64 : 54} delay={start} color={isHub ? colors.violet : colors.cyan} />
              <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", flex: 1, minWidth: 0 }}>
                <UrduText variant="urduCaption" style={{ paddingBlock: 0, fontSize: isHub ? 34 : 30, textAlign: "right" }}>
                  {node.label.ur}
                </UrduText>
                {node.label.en ? (
                  <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 20, fontWeight: 600 }}>
                    {node.label.en}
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
