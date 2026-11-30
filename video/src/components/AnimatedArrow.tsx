import { colors } from "../theme/tokens";

export type Point = readonly [number, number];

const pathLength = (pts: readonly Point[]) =>
  pts.slice(1).reduce((sum, p, i) => {
    const q = pts[i] as Point;
    return sum + Math.hypot(p[0] - q[0], p[1] - q[1]);
  }, 0);

/**
 * A connector that draws itself along a polyline. Render inside an <svg>.
 * `progress` 0..1 is supplied by the parent so arrows stay synchronised
 * with whatever they connect.
 */
export const AnimatedArrow: React.FC<{
  points: readonly Point[];
  progress: number;
  color?: string;
  width?: number;
  head?: boolean;
}> = ({ points, progress, color = colors.cyan, width = 3, head = true }) => {
  if (points.length < 2 || progress <= 0) return null;
  const total = pathLength(points);
  const p = Math.min(1, progress);
  const d = points.map((pt, i) => `${i === 0 ? "M" : "L"} ${pt[0]} ${pt[1]}`).join(" ");
  const end = points[points.length - 1] as Point;
  const prev = points[points.length - 2] as Point;
  const angle = (Math.atan2(end[1] - prev[1], end[0] - prev[0]) * 180) / Math.PI;
  const headOpacity = Math.max(0, (p - 0.85) / 0.15);
  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={width}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={total}
        strokeDashoffset={total * (1 - p)}
        opacity={0.9}
        style={{ filter: `drop-shadow(0 0 6px ${color}88)` }}
      />
      {head ? (
        <polygon
          points="0,-8 16,0 0,8"
          fill={color}
          opacity={headOpacity}
          transform={`translate(${end[0]} ${end[1]}) rotate(${angle}) translate(-14 0)`}
        />
      ) : null}
    </g>
  );
};
