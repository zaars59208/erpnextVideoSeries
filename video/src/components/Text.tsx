import type { CSSProperties, ReactNode } from "react";
import { isolateLtrRuns } from "../text/bidi";
import { colors, fonts, type } from "../theme/tokens";

type UrduVariant = "urduDisplay" | "urduH1" | "urduBody" | "urduCaption";

/**
 * Nastaliq ink reaches well outside the line box: descenders such as the tail of
 * ے or the stem of ہم hang about 0.4em below it, and tall strokes (گ ک) rise above it.
 * These floors reserve that room so the English line or neighbour underneath is
 * never overlapped. A caller can ask for more padding, but never less.
 */
export const URDU_DESCENDER_ROOM = 0.42;
export const URDU_ASCENDER_ROOM = 0.14;

const px = (v: unknown): number => (typeof v === "number" ? v : 0);

/**
 * Urdu text: RTL, Nastaliq, isolated English runs, generous line height
 * (Nastaliq ascenders/descenders clip with normal line heights).
 */
export const UrduText: React.FC<{
  children: string;
  variant?: UrduVariant;
  color?: string;
  style?: CSSProperties;
}> = ({ children, variant = "urduBody", color = colors.text, style }) => {
  const t = type[variant];
  const { paddingBlock, paddingTop, paddingBottom, ...rest } = style ?? {};
  const size = typeof rest.fontSize === "number" ? rest.fontSize : t.size;
  const top = Math.max(px(paddingTop ?? paddingBlock), size * URDU_ASCENDER_ROOM);
  const bottom = Math.max(px(paddingBottom ?? paddingBlock), size * URDU_DESCENDER_ROOM);
  return (
    <div
      dir="rtl"
      lang="ur"
      style={{
        fontFamily: `"${fonts.urdu}", serif`,
        fontSize: t.size,
        fontWeight: t.weight,
        lineHeight: t.lineHeight,
        color,
        unicodeBidi: "isolate",
        textAlign: "center",
        ...rest,
        paddingTop: top,
        paddingBottom: bottom,
      }}
    >
      {isolateLtrRuns(children)}
    </div>
  );
};

type LatinVariant = "display" | "h1" | "h2" | "body" | "caption" | "overline";

export const LatinText: React.FC<{
  children: ReactNode;
  variant?: LatinVariant;
  color?: string;
  style?: CSSProperties;
}> = ({ children, variant = "body", color = colors.text, style }) => {
  const t = type[variant];
  return (
    <div
      dir="ltr"
      lang="en"
      style={{
        fontFamily: `"${fonts.latin}", sans-serif`,
        fontSize: t.size,
        fontWeight: t.weight,
        letterSpacing: t.tracking,
        lineHeight: 1.15,
        color,
        textTransform: variant === "overline" ? "uppercase" : undefined,
        ...style,
      }}
    >
      {children}
    </div>
  );
};
