import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { LatinText, UrduText } from "../components/Text";
import { colors, gradients, layout, motion } from "../theme/tokens";

/**
 * Glossary lower third: introduces an English ERPNext term with its Urdu
 * explanation the first time it is spoken. Anchored bottom-right (the
 * start of an Urdu line) in the reserved strip below the content area
 * (SceneLayout keeps the bottom CONTENT_BOTTOM px free), so it never covers
 * scene content.
 */
export const LowerThird: React.FC<{ term: string; explanation: string; durationInFrames: number }> = ({
  term,
  explanation,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: motion.spring, durationInFrames: 18 });
  const exit = interpolate(frame, [durationInFrames - 12, durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const bar = interpolate(frame, [0, 14], [0, 1], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        position: "absolute",
        right: layout.safeX,
        bottom: 26,
        maxWidth: 980,
        display: "flex",
        flexDirection: "row-reverse",
        alignItems: "stretch",
        opacity: enter * exit,
        transform: `translateX(${interpolate(enter, [0, 1], [60, 0])}px)`,
      }}
    >
      <div style={{ width: 8, borderRadius: 8, background: gradients.accent, transform: `scaleY(${bar})` }} />
      <div
        style={{
          background: "rgba(10,16,36,0.92)",
          border: `1px solid ${colors.hairline}`,
          borderRight: "none",
          borderRadius: "16px 0 0 16px",
          padding: "10px 28px 8px",
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-end",
          boxShadow: "0 20px 60px rgba(0,0,0,0.5)",
        }}
      >
        <LatinText variant="body" color={colors.cyan} style={{ fontWeight: 800, fontSize: 34 }}>
          {term}
        </LatinText>
        <UrduText variant="urduCaption" style={{ textAlign: "right", paddingBlock: 0, fontSize: 28 }}>
          {explanation}
        </UrduText>
      </div>
    </div>
  );
};
