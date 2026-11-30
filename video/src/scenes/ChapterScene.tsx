import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { AccentLine } from "../components/AccentLine";
import { enterUp } from "../components/motion";
import { LatinText, UrduText } from "../components/Text";
import { type ChapterVisual, pad2 } from "../lesson/types";
import { colors, fonts } from "../theme/tokens";

/** Chapter divider: oversized outlined numeral with a light streak. */
export const ChapterScene: React.FC<{ visual: ChapterVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const streak = interpolate(frame, [4, 40], [-30, 130], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const numberDrift = interpolate(frame, [0, 150], [30, 0], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
      {/* Light streak across the canvas */}
      <div
        style={{
          position: "absolute",
          top: "48%",
          left: `${streak}%`,
          width: "40%",
          height: 2,
          background: `linear-gradient(90deg, transparent, ${colors.cyan}, transparent)`,
          opacity: 0.7,
        }}
      />
      <div
        style={{
          position: "absolute",
          fontFamily: `"${fonts.latin}", sans-serif`,
          fontWeight: 800,
          fontSize: 420,
          lineHeight: 1,
          color: "transparent",
          WebkitTextStroke: `2px ${colors.cyan}55`,
          transform: `translateX(${numberDrift}px)`,
          opacity: interpolate(frame, [0, 18], [0, 1], { extrapolateRight: "clamp" }),
          letterSpacing: -12,
        }}
      >
        {pad2(visual.chapter_number)}
      </div>
      <div style={enterUp(frame, fps, 8, 20)}>
        <LatinText variant="overline" color={colors.cyan}>
          Chapter {visual.chapter_number}
        </LatinText>
      </div>
      <div style={{ ...enterUp(frame, fps, 12, 30), marginTop: 10 }}>
        <UrduText variant="urduDisplay">{visual.title.ur}</UrduText>
      </div>
      {visual.title.en ? (
        <div style={enterUp(frame, fps, 18, 20)}>
          <LatinText variant="h2" color={colors.textMuted} style={{ fontWeight: 600 }}>
            {visual.title.en}
          </LatinText>
        </div>
      ) : null}
      <div style={{ height: 30 }} />
      <AccentLine width={420} delay={20} />
    </AbsoluteFill>
  );
};
