import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { gradients, motion } from "../theme/tokens";

/** A cyan→violet rule that draws itself from the centre outwards. */
export const AccentLine: React.FC<{ width: number; delay?: number; thickness?: number }> = ({
  width,
  delay = 0,
  thickness = 4,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay, fps, config: motion.spring, durationInFrames: 24 });
  return (
    <div
      style={{
        width: width * p,
        height: thickness,
        borderRadius: thickness,
        background: gradients.accent,
        boxShadow: "0 0 24px rgba(34,211,238,0.45)",
        margin: "0 auto",
      }}
    />
  );
};
