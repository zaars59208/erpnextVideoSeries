import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card, Pill } from "../components/Card";
import { Counter } from "../components/Counter";
import { AnimatedIcon } from "../components/Icon";
import { enterUp } from "../components/motion";
import { SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { BusinessExampleVisual } from "../lesson/types";
import { parseDisplayNumber } from "../text/numbers";
import { colors, fonts, motion } from "../theme/tokens";

/** Urdu names of the course's fictional businesses. */
const URDU_BUSINESS_NAMES: Record<string, string> = {
  "Al-Madina Auto Parts": "المدینہ آٹو پارٹس",
};

/**
 * Practical example. Always carries a visible "example" tag, so viewers can
 * tell our illustration apart from documented ERPNext facts.
 */
export const BusinessExampleScene: React.FC<{ visual: BusinessExampleVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const urduName = URDU_BUSINESS_NAMES[visual.business];
  const n = visual.data_points.length;

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ display: "flex", gap: 40, width: "100%" }}>
        {/* Data points (left) */}
        <div
          dir="rtl"
          style={{
            flex: 1,
            display: "grid",
            gridTemplateColumns: n > 1 ? "1fr 1fr" : "1fr",
            gap: 26,
            alignContent: "center",
          }}
        >
          {visual.data_points.map((dp, i) => {
            const start = reveal.at(i, n, 0.7) + 10;
            const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 20 });
            const num = parseDisplayNumber(dp.value);
            return (
              <Card
                key={`${dp.label.ur}-${i}`}
                style={{
                  padding: "26px 30px",
                  opacity: p,
                  transform: `translateY(${interpolate(p, [0, 1], [26, 0])}px)`,
                }}
              >
                <div
                  dir="ltr"
                  style={{
                    fontFamily: `"${fonts.latin}", sans-serif`,
                    fontWeight: 800,
                    fontSize: 64,
                    color: colors.cyan,
                    textAlign: "right",
                    lineHeight: 1.1,
                  }}
                >
                  {num ? (
                    <Counter
                      value={num.value}
                      decimals={num.decimals}
                      prefix={num.prefix}
                      suffix={num.suffix}
                      start={start}
                      duration={36}
                    />
                  ) : (
                    dp.value
                  )}
                </div>
                <UrduText variant="urduCaption" style={{ textAlign: "right", paddingBlock: 0, fontSize: 30 }}>
                  {dp.label.ur}
                </UrduText>
                {dp.label.en ? (
                  <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 20, textAlign: "right" }}>
                    {dp.label.en}
                  </LatinText>
                ) : null}
              </Card>
            );
          })}
        </div>

        {/* Business card (right, read first) */}
        <Card
          style={{
            width: 860,
            padding: "36px 44px",
            display: "flex",
            flexDirection: "column",
            gap: 20,
            ...enterUp(frame, fps, 4, 30),
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <Pill color={colors.warning}>Example · مثال</Pill>
            <div style={{ display: "flex", flexDirection: "row-reverse", alignItems: "center", gap: 20 }}>
              <AnimatedIcon name="shop" size={76} delay={6} />
              <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
                {urduName ? (
                  <UrduText variant="urduBody" style={{ paddingBlock: 0, fontWeight: 700 }}>
                    {urduName}
                  </UrduText>
                ) : null}
                <LatinText variant="caption" color={colors.textMuted} style={{ fontWeight: 700 }}>
                  {visual.business}
                </LatinText>
              </div>
            </div>
          </div>
          <div style={{ height: 1, background: colors.hairline }} />
          <div style={enterUp(frame, fps, 14, 18)}>
            <UrduText variant="urduBody" style={{ textAlign: "right", fontSize: 40 }}>
              {visual.scenario}
            </UrduText>
          </div>
        </Card>
      </div>
    </SceneLayout>
  );
};
