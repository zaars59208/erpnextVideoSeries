import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card } from "../components/Card";
import { AnimatedIcon } from "../components/Icon";
import { SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { BulletListVisual } from "../lesson/types";
import { colors, motion } from "../theme/tokens";

/**
 * Points appear one by one while they are spoken. The point currently being
 * discussed is highlighted; earlier points settle back.
 */
export const BulletListScene: React.FC<{ visual: BulletListVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const n = visual.bullets.length;
  const starts = visual.bullets.map((_, i) => reveal.at(i, n, 0.75));
  const active = starts.reduce((acc, s, i) => (frame >= s ? i : acc), -1);
  const rowHeight = n <= 4 ? 118 : n === 5 ? 102 : 88;

  return (
    <SceneLayout heading={visual.heading}>
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: n <= 4 ? 22 : 16,
          width: "100%",
          justifyContent: "center",
        }}
      >
        {visual.bullets.map((bullet, i) => {
          const start = starts[i] ?? 0;
          const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 22 });
          const isActive = i === active;
          return (
            <Card
              key={`${bullet.text.ur}-${i}`}
              accent={isActive ? colors.cyan : null}
              glow={isActive}
              style={{
                height: rowHeight,
                display: "flex",
                flexDirection: "row-reverse",
                alignItems: "center",
                gap: 30,
                padding: "0 36px",
                opacity: p * (active > i ? 0.78 : 1),
                transform: `translateX(${interpolate(p, [0, 1], [-60, 0])}px)`,
              }}
            >
              <AnimatedIcon name={bullet.icon} size={rowHeight * 0.58} delay={start} active={isActive} />
              <UrduText variant="urduBody" style={{ textAlign: "right", paddingBlock: 0, flex: 1 }}>
                {bullet.text.ur}
              </UrduText>
              {bullet.text.en ? (
                <LatinText
                  variant="caption"
                  color={isActive ? colors.cyan : colors.textMuted}
                  style={{ fontWeight: 600 }}
                >
                  {bullet.text.en}
                </LatinText>
              ) : null}
            </Card>
          );
        })}
      </div>
    </SceneLayout>
  );
};
