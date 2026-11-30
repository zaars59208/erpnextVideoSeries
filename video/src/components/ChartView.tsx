import { Easing, interpolate, useCurrentFrame } from "remotion";
import type { Chart } from "../lesson/types";
import { colors, fonts } from "../theme/tokens";

const SERIES_COLORS = [colors.cyan, colors.violet, colors.success, colors.warning, "#F472B6", "#60A5FA"];

const ease = (frame: number, start: number, duration: number) =>
  interpolate(frame, [start, start + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

const axisLabel = {
  fontFamily: `"${fonts.latin}", sans-serif`,
  fontSize: 20,
  fontWeight: 600,
  fill: colors.textMuted,
} as const;

/** Animated bar / line / donut chart drawn in SVG. */
export const ChartView: React.FC<{ chart: Chart; width: number; height: number; start: number }> = ({
  chart,
  width,
  height,
  start,
}) => {
  const frame = useCurrentFrame();
  const pts = chart.points;
  const max = Math.max(...pts.map((p) => p.value), 1);
  const padX = 40;
  const padTop = 40;
  const padBottom = 44;
  const plotH = height - padTop - padBottom;

  if (chart.kind === "donut") {
    const total = pts.reduce((s, p) => s + p.value, 0) || 1;
    const r = Math.min(width * 0.25, height * 0.4);
    const c = 2 * Math.PI * r;
    const cx = width * 0.3;
    const cy = height / 2;
    const prog = ease(frame, start, 40);
    let acc = 0;
    return (
      <svg width={width} height={height}>
        <circle cx={cx} cy={cy} r={r} fill="none" stroke={colors.hairline} strokeWidth={34} />
        {pts.map((p, i) => {
          const frac = p.value / total;
          const seg = (
            <circle
              key={p.label}
              cx={cx}
              cy={cy}
              r={r}
              fill="none"
              stroke={SERIES_COLORS[i % SERIES_COLORS.length]}
              strokeWidth={34}
              strokeDasharray={`${c * frac * prog} ${c}`}
              strokeDashoffset={-c * acc * prog}
              transform={`rotate(-90 ${cx} ${cy})`}
            />
          );
          acc += frac;
          return seg;
        })}
        {pts.map((p, i) => (
          <g key={`legend-${p.label}`} opacity={ease(frame, start + 10 + i * 5, 12)}>
            <rect x={width * 0.6} y={cy - pts.length * 22 + i * 44} width={18} height={18} rx={4} fill={SERIES_COLORS[i % SERIES_COLORS.length]} />
            <text x={width * 0.6 + 32} y={cy - pts.length * 22 + i * 44 + 16} style={{ ...axisLabel, fill: colors.text }}>
              {p.label} · {Math.round((p.value / total) * 100)}%
            </text>
          </g>
        ))}
      </svg>
    );
  }

  const step = (width - padX * 2) / pts.length;
  const y = (v: number) => padTop + plotH * (1 - v / max);

  if (chart.kind === "line") {
    const coords = pts.map((p, i) => [padX + step * (i + 0.5), y(p.value)] as const);
    const d = coords.map(([px, py], i) => `${i ? "L" : "M"} ${px} ${py}`).join(" ");
    const len = coords.slice(1).reduce((s, [px, py], i) => {
      const [qx, qy] = coords[i] as readonly [number, number];
      return s + Math.hypot(px - qx, py - qy);
    }, 0);
    const prog = ease(frame, start, 45);
    return (
      <svg width={width} height={height}>
        <line x1={padX} x2={width - padX} y1={padTop + plotH} y2={padTop + plotH} stroke={colors.hairline} />
        <path d={d} fill="none" stroke={colors.cyan} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - prog)} style={{ filter: `drop-shadow(0 0 10px ${colors.cyan}88)` }} />
        {coords.map(([px, py], i) => (
          <g key={pts[i]?.label} opacity={prog >= (i + 0.5) / pts.length ? 1 : 0}>
            <circle cx={px} cy={py} r={8} fill={colors.navy900} stroke={colors.cyan} strokeWidth={4} />
            <text x={px} y={height - 12} textAnchor="middle" style={axisLabel}>
              {pts[i]?.label}
            </text>
          </g>
        ))}
      </svg>
    );
  }

  // bar
  const barW = Math.min(90, step * 0.55);
  return (
    <svg width={width} height={height}>
      <defs>
        <linearGradient id="barGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={colors.cyan} />
          <stop offset="100%" stopColor={colors.violet} />
        </linearGradient>
      </defs>
      <line x1={padX} x2={width - padX} y1={padTop + plotH} y2={padTop + plotH} stroke={colors.hairline} />
      {pts.map((p, i) => {
        const g = ease(frame, start + i * 5, 30);
        const h = plotH * (p.value / max) * g;
        const x = padX + step * (i + 0.5) - barW / 2;
        return (
          <g key={p.label}>
            <rect x={x} y={padTop + plotH - h} width={barW} height={h} rx={10} fill="url(#barGradient)" />
            <text x={x + barW / 2} y={padTop + plotH - h - 12} textAnchor="middle" opacity={g} style={{ ...axisLabel, fill: colors.text, fontWeight: 700 }}>
              {Math.round(p.value * g).toLocaleString("en-US")}
            </text>
            <text x={x + barW / 2} y={height - 12} textAnchor="middle" style={axisLabel}>
              {p.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
};
