import { interpolate, useCurrentFrame } from "remotion";
import { UrduText } from "../components/Text";
import { useLesson } from "../lesson/context";

/** Burned-in Urdu subtitles (optional; YouTube captions are uploaded separately). */
export const SubtitleOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const { subtitles, burn_subtitles } = useLesson();
  if (!burn_subtitles) return null;
  const cue = subtitles.find((c) => frame >= c.start_frame && frame < c.end_frame);
  if (!cue) return null;
  const o = interpolate(frame, [cue.start_frame, cue.start_frame + 4, cue.end_frame - 4, cue.end_frame], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 36,
        display: "flex",
        justifyContent: "center",
        opacity: o,
      }}
    >
      <div
        style={{
          maxWidth: 1500,
          background: "rgba(6,11,26,0.82)",
          borderRadius: 14,
          padding: "0 30px",
        }}
      >
        <UrduText variant="urduCaption" style={{ fontSize: 38, lineHeight: 1.8 }}>
          {cue.text}
        </UrduText>
      </div>
    </div>
  );
};
