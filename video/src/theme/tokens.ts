/**
 * Design tokens for the WebPenter ERPNext Urdu Course.
 * Every component reads from here; never hard-code colours or sizes in scenes.
 * See docs/VIDEO_STYLE_GUIDE.md for the rules behind these values.
 */

export const colors = {
  // Canvas
  navy950: "#060B1A",
  navy900: "#0A1024", // primary background
  navy800: "#0F1733",
  navy700: "#16204A",
  surface: "rgba(255,255,255,0.04)", // cards on navy
  surfaceStrong: "rgba(255,255,255,0.07)",
  hairline: "rgba(255,255,255,0.10)",

  // Text
  text: "#FFFFFF",
  textMuted: "#A9B4D0",
  textSubtle: "#6B7699",

  // Course accents (content & motion)
  cyan: "#22D3EE",
  cyanSoft: "rgba(34,211,238,0.16)",
  violet: "#8B5CF6",
  violetSoft: "rgba(139,92,246,0.16)",

  // Semantic
  success: "#34D399",
  warning: "#FBBF24",
  danger: "#F87171",

  // Brand marks. Producer green is used ONLY around WebPenter identity
  // moments (ident, credit, end card) - never as a generic accent.
  webpenterGreen: "#3DB44C",
  // ERPNext blue lives inside the official logo file. Do not recolour the
  // logo and do not use this as a UI colour that could suggest official branding.
  erpnextBlue: "#0089FF",
} as const;

export const gradients = {
  accent: `linear-gradient(90deg, ${colors.cyan} 0%, ${colors.violet} 100%)`,
  background: `radial-gradient(120% 90% at 50% 0%, ${colors.navy700} 0%, ${colors.navy900} 55%, ${colors.navy950} 100%)`,
} as const;

export const fonts = {
  latin: "Inter",
  urdu: "Noto Nastaliq Urdu",
  mono: "\"JetBrains Mono\", ui-monospace, monospace",
} as const;

/** Type scale in px at 1920x1080. Urdu sizes are tuned for Nastaliq's smaller x-height. */
export const type = {
  display: { size: 120, weight: 800, tracking: -2.5 },
  h1: { size: 84, weight: 700, tracking: -1.5 },
  h2: { size: 60, weight: 700, tracking: -0.8 },
  body: { size: 40, weight: 500, tracking: 0 },
  caption: { size: 28, weight: 500, tracking: 0.2 },
  overline: { size: 24, weight: 700, tracking: 6 },
  urduDisplay: { size: 96, weight: 700, lineHeight: 2.0 },
  urduH1: { size: 72, weight: 600, lineHeight: 1.95 },
  urduBody: { size: 44, weight: 500, lineHeight: 1.9 },
  urduCaption: { size: 34, weight: 500, lineHeight: 1.85 },
} as const;

export const layout = {
  width: 1920,
  height: 1080,
  fps: 30,
  safeX: 120, // title-safe margins (approx. 6%)
  safeY: 80,
  radius: 28,
  radiusSm: 16,
} as const;

/** Motion language: calm, confident, no bouncy gimmicks. */
export const motion = {
  spring: { damping: 200, stiffness: 120, mass: 1 }, // smooth, no overshoot
  springSoft: { damping: 26, stiffness: 90, mass: 1 }, // slight settle for logos
  enterFrames: 18,
  exitFrames: 12,
  stagger: 6,
} as const;

export const shadows = {
  card: "0 30px 80px rgba(0,0,0,0.45), 0 2px 0 rgba(255,255,255,0.04) inset",
  glowCyan: `0 0 80px ${colors.cyanSoft}`,
} as const;
