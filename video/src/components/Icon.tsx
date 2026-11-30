import {
  Boxes,
  Calculator,
  ChartColumn,
  CircleCheck,
  ClipboardList,
  Cloud,
  Database,
  Factory,
  FileChartColumn,
  Handshake,
  IdCard,
  Lightbulb,
  type LucideIcon,
  Package,
  ReceiptText,
  Settings,
  Store,
  TriangleAlert,
  Truck,
  UserCog,
  UserRound,
  Wallet,
  Warehouse,
  Workflow,
} from "lucide-react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { IconName } from "../lesson/types";
import { colors, motion } from "../theme/tokens";

/**
 * Schema icon vocabulary -> Lucide (ISC licence). `Record<IconName, ...>` makes
 * the type-checker fail if the schema gains an icon we have not mapped.
 */
export const ICONS: Record<IconName, LucideIcon> = {
  item: Package,
  stock: Boxes,
  warehouse: Warehouse,
  customer: UserRound,
  supplier: Handshake,
  invoice: ReceiptText,
  order: ClipboardList,
  payment: Wallet,
  accounting: Calculator,
  report: FileChartColumn,
  chart: ChartColumn,
  user: UserCog,
  settings: Settings,
  automation: Workflow,
  manufacturing: Factory,
  hr: IdCard,
  check: CircleCheck,
  warning: TriangleAlert,
  lightbulb: Lightbulb,
  database: Database,
  cloud: Cloud,
  shop: Store,
  truck: Truck,
};

/**
 * Icon in a soft circular badge. Pops in with a spring and emits a single
 * ring pulse - noticeable but calm.
 */
export const AnimatedIcon: React.FC<{
  name: IconName | null;
  size?: number;
  delay?: number;
  color?: string;
  active?: boolean;
}> = ({ name, size = 64, delay = 0, color = colors.cyan, active = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay, fps, config: motion.springSoft });
  const ring = interpolate(frame - delay, [4, 28], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const Glyph = ICONS[name ?? "lightbulb"];
  return (
    <div
      style={{
        position: "relative",
        width: size,
        height: size,
        flexShrink: 0,
        opacity: p,
        transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`,
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: "50%",
          border: `2px solid ${color}`,
          opacity: (1 - ring) * 0.6,
          transform: `scale(${1 + ring * 0.6})`,
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: "50%",
          background: `radial-gradient(circle at 30% 25%, ${color}40, ${color}14 70%)`,
          border: `1px solid ${color}${active ? "CC" : "55"}`,
          boxShadow: active ? `0 0 32px ${color}66` : "none",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Glyph size={size * 0.5} color={color} strokeWidth={1.8} />
      </div>
    </div>
  );
};
