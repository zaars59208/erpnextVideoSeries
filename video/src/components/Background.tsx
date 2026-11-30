import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, gradients } from "../theme/tokens";

/**
 * The course canvas: deep navy gradient, a faint engineering grid and two
 * slow, blurred light fields (cyan + violet). Motion is deliberately slow
 * so it adds depth without competing with the content.
 */
export const Background: React.FC<{ grid?: boolean; intensity?: number }> = ({
  grid = true,
  intensity = 1,
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const t = frame / fps;

  const orb = (phase: number, radius: number) => ({
    x: Math.sin(t * 0.18 + phase) * radius,
    y: Math.cos(t * 0.14 + phase) * radius * 0.6,
  });
  const a = orb(0, 120);
  const b = orb(2.4, 140);
  const gridShift = (t * 6) % 80;

  return (
    <AbsoluteFill style={{ background: gradients.background, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          width: 1100,
          height: 1100,
          left: width * 0.12 + a.x,
          top: -height * 0.35 + a.y,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${colors.cyan} 0%, transparent 65%)`,
          opacity: 0.16 * intensity,
          filter: "blur(40px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 1200,
          height: 1200,
          right: -width * 0.08 + b.x,
          bottom: -height * 0.55 + b.y,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${colors.violet} 0%, transparent 65%)`,
          opacity: 0.18 * intensity,
          filter: "blur(50px)",
        }}
      />
      {grid ? (
        <AbsoluteFill
          style={{
            backgroundImage: `linear-gradient(${colors.hairline} 1px, transparent 1px), linear-gradient(90deg, ${colors.hairline} 1px, transparent 1px)`,
            backgroundSize: "80px 80px",
            backgroundPosition: `0 ${gridShift}px`,
            opacity: interpolate(intensity, [0, 1], [0, 0.35]),
            maskImage: "radial-gradient(ellipse 70% 60% at 50% 45%, black 0%, transparent 100%)",
          }}
        />
      ) : null}
      {/* Vignette for focus */}
      <AbsoluteFill
        style={{ background: "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.45) 100%)" }}
      />
    </AbsoluteFill>
  );
};
