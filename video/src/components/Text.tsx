import type { CSSProperties, ReactNode } from "react";
import { isolateLtrRuns } from "../text/bidi";
import { colors, fonts, type } from "../theme/tokens";

type UrduVariant = "urduDisplay" | "urduH1" | "urduBody" | "urduCaption";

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
        // Keep Nastaliq's tall glyphs inside their box.
        paddingBlock: t.size * 0.1,
        ...style,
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
