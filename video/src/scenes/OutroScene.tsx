import { Play } from "lucide-react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { WebPenterLogo } from "../brand/Logos";
import { Card, Pill } from "../components/Card";
import { enterUp } from "../components/motion";
import { LatinText, UrduText } from "../components/Text";
import { type OutroVisual, pad2, parseLessonId } from "../lesson/types";
import { colors, gradients, motion } from "../theme/tokens";

/**
 * End card: call to action, next lesson, producer credit and the trademark
 * notice. Only the WebPenter mark appears here (never combined with ERPNext's).
 */
export const OutroScene: React.FC<{ visual: OutroVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const next = visual.next_lesson_id ? parseLessonId(visual.next_lesson_id) : null;
  const card = spring({ frame: frame - 14, fps, config: motion.springSoft });

  return (
    <AbsoluteFill style={{ alignItems: "center", padding: "120px 160px 70px" }}>
      <div style={enterUp(frame, fps, 0, 30)}>
        <UrduText variant="urduDisplay" style={{ fontSize: 88 }}>
          {visual.call_to_action.ur}
        </UrduText>
      </div>
      {visual.call_to_action.en ? (
        <div style={enterUp(frame, fps, 6, 20)}>
          <LatinText variant="h2" color={colors.textMuted} style={{ fontWeight: 600, fontSize: 44 }}>
            {visual.call_to_action.en}
          </LatinText>
        </div>
      ) : null}

      {next ? (
        <Card
          accent={colors.cyan}
          glow
          style={{
            marginTop: 44,
            width: 1100,
            padding: "26px 40px",
            display: "flex",
            alignItems: "center",
            gap: 34,
            opacity: card,
            transform: `translateY(${interpolate(card, [0, 1], [40, 0])}px)`,
          }}
        >
          <div
            style={{
              width: 104,
              height: 104,
              borderRadius: "50%",
              background: gradients.accent,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
              boxShadow: "0 12px 40px rgba(34,211,238,0.35)",
            }}
          >
            <Play size={48} color={colors.text} fill={colors.text} />
          </div>
          <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
            <Pill>
              Next · اگلا سبق · S{pad2(next.season)} E{pad2(next.episode)}
            </Pill>
            {visual.next_lesson_title ? (
              <>
                <UrduText variant="urduH1" style={{ textAlign: "right", fontSize: 56, paddingBlock: 0, marginTop: 6 }}>
                  {visual.next_lesson_title.ur}
                </UrduText>
                {visual.next_lesson_title.en ? (
                  <LatinText variant="caption" color={colors.textMuted}>
                    {visual.next_lesson_title.en}
                  </LatinText>
                ) : null}
              </>
            ) : null}
          </div>
        </Card>
      ) : null}

      <div style={{ flex: 1 }} />

      {/* Producer credit */}
      <div style={{ display: "flex", alignItems: "center", gap: 22, ...enterUp(frame, fps, 26, 16) }}>
        <WebPenterLogo size={64} />
        <div>
          <LatinText variant="body" style={{ fontWeight: 700, fontSize: 32 }}>
            Produced by WebPenter
          </LatinText>
          <UrduText variant="urduCaption" color={colors.textMuted} style={{ textAlign: "left", paddingBlock: 0, fontSize: 26 }}>
            ویب پینٹر کی پیشکش
          </UrduText>
        </div>
      </div>

      {/* Trademark / non-affiliation notice (required on every video) */}
      <div style={{ marginTop: 22, textAlign: "center", ...enterUp(frame, fps, 34, 10) }}>
        <UrduText variant="urduCaption" color={colors.textSubtle} style={{ fontSize: 22, paddingBlock: 0 }}>
          ERPNext، Frappe Technologies کا ٹریڈ مارک ہے۔ یہ کورس WebPenter نے آزادانہ طور پر تیار کیا ہے۔
        </UrduText>
        <LatinText variant="caption" color={colors.textSubtle} style={{ fontSize: 17 }}>
          ERPNext is a trademark of Frappe Technologies Pvt. Ltd. Produced independently by WebPenter; not
          affiliated with or endorsed by Frappe.
        </LatinText>
      </div>
    </AbsoluteFill>
  );
};
