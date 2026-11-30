import type { CSSProperties, ReactNode } from "react";
import { colors, layout, shadows } from "../theme/tokens";

export const Card: React.FC<{
  children: ReactNode;
  style?: CSSProperties;
  accent?: string | null;
  glow?: boolean;
}> = ({ children, style, accent = null, glow = false }) => (
  <div
    style={{
      position: "relative",
      background: colors.surface,
      border: `1px solid ${accent ? `${accent}88` : colors.hairline}`,
      borderRadius: layout.radius,
      boxShadow: glow && accent ? `${shadows.card}, 0 0 48px ${accent}33` : shadows.card,
      ...style,
    }}
  >
    {children}
  </div>
);

/** Small rounded label, e.g. "EXAMPLE". */
export const Pill: React.FC<{ children: ReactNode; color?: string; style?: CSSProperties }> = ({
  children,
  color = colors.cyan,
  style,
}) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 12,
      padding: "4px 18px",
      borderRadius: 999,
      background: `${color}1F`,
      border: `1px solid ${color}66`,
      color,
      fontFamily: "Inter, sans-serif",
      fontWeight: 700,
      fontSize: 20,
      letterSpacing: 2,
      textTransform: "uppercase",
      whiteSpace: "nowrap",
      ...style,
    }}
  >
    {children}
  </div>
);
