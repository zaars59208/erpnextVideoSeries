import { AbsoluteFill } from "remotion";
import { ErpNextLogo, WebPenterLogo } from "../brand/Logos";
import { Background } from "../components/Background";
import { LatinText, UrduText } from "../components/Text";
import { colors, layout, shadows } from "../theme/tokens";

/**
 * A single still rendered in CI for design review. It doubles as the Urdu
 * rendering test card: every tricky case (mixed English, numbers, Urdu
 * punctuation ، ۔ ؟, a line that starts with English) appears here, so a
 * broken font, reversed words or tofu boxes are obvious at a glance.
 */
export const URDU_TEST_LINES = [
  "ERPNext ایک open source ERP سسٹم ہے۔",
  "المدینہ آٹو پارٹس نے 1,500 روپے کی Sales Invoice بنائی۔",
  "کیا آپ نے Item Code درج کیا؟ جی ہاں، BRK-001 درج ہے۔",
  "Stock Entry سے گودام (Warehouse) میں مال منتقل کریں۔",
] as const;

const Swatch: React.FC<{ name: string; hex: string; note: string }> = ({ name, hex, note }) => (
  <div style={{ display: "flex", flexDirection: "column", gap: 10, width: 170 }}>
    <div
      style={{
        height: 96,
        borderRadius: layout.radiusSm,
        background: hex,
        border: `1px solid ${colors.hairline}`,
      }}
    />
    <LatinText variant="caption" style={{ fontSize: 22, fontWeight: 700 }}>
      {name}
    </LatinText>
    <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 18 }}>
      {hex} · {note}
    </LatinText>
  </div>
);

const Card: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({
  children,
  style,
}) => (
  <div
    style={{
      background: colors.surface,
      border: `1px solid ${colors.hairline}`,
      borderRadius: layout.radius,
      boxShadow: shadows.card,
      padding: 40,
      ...style,
    }}
  >
    {children}
  </div>
);

export const BrandBoard: React.FC = () => (
  <AbsoluteFill>
    <Background intensity={0.8} />
    <AbsoluteFill style={{ padding: `${layout.safeY}px ${layout.safeX}px`, gap: 36 }}>
      <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
        <LatinText variant="h2">ERPNext Urdu Course — Brand Board</LatinText>
        <LatinText variant="overline" color={colors.cyan}>
          v1 · WebPenter
        </LatinText>
      </div>

      <div style={{ display: "flex", gap: 36 }}>
        <Card style={{ display: "flex", gap: 56, alignItems: "center", width: 760 }}>
          <div style={{ textAlign: "center" }}>
            <WebPenterLogo size={150} style={{ margin: "0 auto" }} />
            <LatinText variant="caption" style={{ marginTop: 18, fontSize: 22 }}>
              Producer
            </LatinText>
            <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 18 }}>
              ident · credit · end card
            </LatinText>
          </div>
          <div style={{ width: 1, alignSelf: "stretch", background: colors.hairline }} />
          <div style={{ textAlign: "center" }}>
            <ErpNextLogo size={150} style={{ margin: "0 auto" }} />
            <LatinText variant="caption" style={{ marginTop: 18, fontSize: 22 }}>
              Subject identifier
            </LatinText>
            <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 18 }}>
              unmodified · never a lockup
            </LatinText>
          </div>
        </Card>
        <Card style={{ flex: 1, display: "flex", gap: 22, flexWrap: "wrap" }}>
          <Swatch name="Navy 900" hex={colors.navy900} note="canvas" />
          <Swatch name="Cyan" hex={colors.cyan} note="accent" />
          <Swatch name="Violet" hex={colors.violet} note="accent" />
          <Swatch name="WebPenter" hex={colors.webpenterGreen} note="producer only" />
        </Card>
      </div>

      <Card style={{ flex: 1, display: "flex", flexDirection: "column", gap: 4 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <LatinText variant="overline" color={colors.textMuted}>
            Urdu rendering test · Noto Nastaliq Urdu
          </LatinText>
          <LatinText variant="caption" color={colors.textMuted} style={{ fontSize: 20 }}>
            Inter 800 / 500 for Latin
          </LatinText>
        </div>
        {URDU_TEST_LINES.map((line) => (
          <UrduText key={line} variant="urduCaption" style={{ textAlign: "right" }}>
            {line}
          </UrduText>
        ))}
      </Card>

      <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 18 }}>
        ERPNext and the ERPNext logo are trademarks of Frappe Technologies Pvt. Ltd. This course is
        produced independently by WebPenter and is not affiliated with or endorsed by Frappe.
      </LatinText>
    </AbsoluteFill>
  </AbsoluteFill>
);
