import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Card } from "../components/Card";
import { ChartView } from "../components/ChartView";
import { Counter } from "../components/Counter";
import { BODY_HEIGHT, BODY_WIDTH, SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useReveal } from "../lesson/context";
import type { DashboardVisual } from "../lesson/types";
import { colors, fonts, motion } from "../theme/tokens";

const METRIC_H = 168;
const GAP = 26;

export const DashboardScene: React.FC<{ visual: DashboardVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const m = visual.metrics.length;
  const hasMetrics = m > 0;
  const chartTop = hasMetrics ? METRIC_H + GAP : 0;
  const chartH = BODY_HEIGHT - chartTop;
  const chartStart = reveal.at(m, m + 1, 0.6);

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ position: "relative", width: BODY_WIDTH, height: BODY_HEIGHT }}>
        {hasMetrics ? (
          <div dir="rtl" style={{ display: "flex", gap: GAP, height: METRIC_H }}>
            {visual.metrics.map((metric, i) => {
              const start = reveal.at(i, m + 1, 0.6);
              const p = spring({ frame: frame - start, fps, config: motion.spring, durationInFrames: 20 });
              return (
                <Card
                  key={`${metric.label.ur}-${i}`}
                  style={{
                    flex: 1,
                    padding: "20px 30px",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                    opacity: p,
                    transform: `translateY(${interpolate(p, [0, 1], [24, 0])}px)`,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                    <UrduText variant="urduCaption" style={{ paddingBlock: 0, fontSize: 28 }}>
                      {metric.label.ur}
                    </UrduText>
                    {metric.label.en ? (
                      <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 18 }}>
                        {metric.label.en}
                      </LatinText>
                    ) : null}
                  </div>
                  <div
                    dir="ltr"
                    style={{
                      fontFamily: `"${fonts.latin}", sans-serif`,
                      fontWeight: 800,
                      fontSize: 54,
                      color: colors.text,
                      textAlign: "right",
                    }}
                  >
                    <Counter
                      value={metric.value}
                      decimals={metric.decimals}
                      prefix={metric.prefix}
                      suffix={metric.suffix}
                      start={start}
                      duration={45}
                    />
                  </div>
                </Card>
              );
            })}
          </div>
        ) : null}
        {visual.chart ? (
          <Card
            style={{
              position: "absolute",
              top: chartTop,
              left: 0,
              width: BODY_WIDTH,
              height: chartH,
              padding: "18px 30px 10px",
              opacity: interpolate(frame, [chartStart - 6, chartStart + 10], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              }),
            }}
          >
            {visual.chart.title ? (
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 20 }}>
                  {visual.chart.title.en ?? ""}
                </LatinText>
                <UrduText variant="urduCaption" style={{ paddingBlock: 0, fontSize: 28 }}>
                  {visual.chart.title.ur}
                </UrduText>
              </div>
            ) : null}
            <ChartView
              chart={visual.chart}
              width={BODY_WIDTH - 60}
              height={chartH - (visual.chart.title ? 86 : 30)}
              start={chartStart}
            />
          </Card>
        ) : null}
      </div>
    </SceneLayout>
  );
};
