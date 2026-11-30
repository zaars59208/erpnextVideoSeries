import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { AccentLine } from "../components/AccentLine";
import { enterUp } from "../components/motion";
import { LatinText, UrduText } from "../components/Text";
import type { TitleVisual } from "../lesson/types";
import { colors } from "../theme/tokens";

/** A single statement on screen - used for key ideas. */
export const TitleScene: React.FC<{ visual: TitleVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", padding: "0 200px" }}>
      <div style={enterUp(frame, fps, 0, 36)}>
        <UrduText variant="urduDisplay" style={{ fontSize: 104 }}>
          {visual.title.ur}
        </UrduText>
      </div>
      {visual.title.en ? (
        <div style={enterUp(frame, fps, 8, 24)}>
          <LatinText variant="h2" color={colors.textMuted} style={{ fontWeight: 600 }}>
            {visual.title.en}
          </LatinText>
        </div>
      ) : null}
      <div style={{ height: 34 }} />
      <AccentLine width={520} delay={14} />
      {visual.subtitle ? (
        <div style={{ ...enterUp(frame, fps, 24, 18), marginTop: 18, textAlign: "center" }}>
          <UrduText variant="urduBody" color={colors.textMuted}>
            {visual.subtitle.ur}
          </UrduText>
          {visual.subtitle.en ? (
            <LatinText variant="caption" color={colors.textSubtle}>
              {visual.subtitle.en}
            </LatinText>
          ) : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
