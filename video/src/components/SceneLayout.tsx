import type { ReactNode } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import type { BilingualText } from "../lesson/types";
import { colors, gradients, layout } from "../theme/tokens";
import { enterUp } from "./motion";
import { LatinText, UrduText } from "./Text";

/** Vertical zones (px): header overlay above, lower third / subtitles / progress below. */
export const CONTENT_TOP = 118;
export const CONTENT_BOTTOM = 175;
const HEADING_HEIGHT = 132;
const HEADING_GAP = 30;

/** Body size available below a heading - for absolutely positioned layouts. */
export const BODY_WIDTH = layout.width - layout.safeX * 2;
export const BODY_HEIGHT =
  layout.height - CONTENT_TOP - CONTENT_BOTTOM - HEADING_HEIGHT - HEADING_GAP;

/** Right-aligned bilingual heading with an accent bar on the reading side. */
export const SceneHeading: React.FC<{ heading: BilingualText }> = ({ heading }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        height: HEADING_HEIGHT,
        display: "flex",
        flexDirection: "row-reverse",
        alignItems: "center",
        gap: 28,
        ...enterUp(frame, fps, 2, 24),
      }}
    >
      <div style={{ width: 8, height: 92, borderRadius: 8, background: gradients.accent }} />
      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
        <UrduText variant="urduH1" style={{ textAlign: "right", paddingBlock: 0, fontSize: 62 }}>
          {heading.ur}
        </UrduText>
        {heading.en ? (
          <LatinText variant="caption" color={colors.textMuted} style={{ marginTop: -4 }}>
            {heading.en}
          </LatinText>
        ) : null}
      </div>
    </div>
  );
};

/** Standard scene canvas: safe margins, optional heading, flexible body. */
export const SceneLayout: React.FC<{ heading?: BilingualText | null; children: ReactNode }> = ({
  heading,
  children,
}) => (
  <AbsoluteFill
    style={{
      padding: `${CONTENT_TOP}px ${layout.safeX}px ${CONTENT_BOTTOM}px`,
      display: "flex",
      flexDirection: "column",
    }}
  >
    {heading ? <SceneHeading heading={heading} /> : null}
    <div
      style={{
        flex: 1,
        position: "relative",
        marginTop: heading ? HEADING_GAP : 0,
        display: "flex",
      }}
    >
      {children}
    </div>
  </AbsoluteFill>
);
