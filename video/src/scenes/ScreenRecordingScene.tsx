import { Lock, Play } from "lucide-react";
import {
  interpolate,
  OffthreadVideo,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Card, Pill } from "../components/Card";
import { enterUp } from "../components/motion";
import { BODY_HEIGHT, SceneLayout } from "../components/SceneLayout";
import { LatinText, UrduText } from "../components/Text";
import { useLesson } from "../lesson/context";
import type { ScreenRecordingVisual } from "../lesson/types";
import { colors, fonts, motion } from "../theme/tokens";

const CHROME_H = 52;

/** Shown until the Phase 8 recorder produces the real clip - clearly labelled, never faked. */
const PendingRecording: React.FC<{ id: string }> = ({ id }) => (
  <div
    style={{
      position: "absolute",
      inset: 0,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      gap: 18,
      backgroundImage: `linear-gradient(${colors.hairline} 1px, transparent 1px), linear-gradient(90deg, ${colors.hairline} 1px, transparent 1px)`,
      backgroundSize: "48px 48px",
    }}
  >
    <div
      style={{
        width: 96,
        height: 96,
        borderRadius: "50%",
        background: `${colors.cyan}22`,
        border: `1px solid ${colors.cyan}88`,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Play size={44} color={colors.cyan} fill={colors.cyan} />
    </div>
    <Pill color={colors.warning}>Recording pending</Pill>
    <LatinText variant="caption" color={colors.textMuted}>
      demos/{id} · recorded in the cloud (Phase 8)
    </LatinText>
  </div>
);

/** Browser-framed ERPNext demo with timed highlight boxes and smooth zoom. */
export const ScreenRecordingScene: React.FC<{ visual: ScreenRecordingVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { recordings } = useLesson();
  const file = recordings[visual.recording_id];
  const frameH = visual.heading ? BODY_HEIGHT : BODY_HEIGHT + 160;
  const viewW = Math.round(((frameH - CHROME_H) * 16) / 9);
  const viewH = frameH - CHROME_H;

  // Zoom follows whichever highlight is active, easing in and out.
  const t = frame / fps;
  const active = visual.highlights.find((h) => t >= h.at_s && t < h.at_s + h.duration_s);
  const zoomIn = active
    ? spring({ frame: frame - Math.round(active.at_s * fps), fps, config: motion.spring, durationInFrames: 18 })
    : 0;
  const zoomOut = active
    ? interpolate(t, [active.at_s + active.duration_s - 0.5, active.at_s + active.duration_s], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;
  const z = active ? 1 + (active.zoom - 1) * zoomIn * zoomOut : 1;
  const origin = active
    ? `${(active.rect.x + active.rect.w / 2) * 100}% ${(active.rect.y + active.rect.h / 2) * 100}%`
    : "50% 50%";

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ width: "100%", display: "flex", justifyContent: "center" }}>
        <Card style={{ width: viewW, height: frameH, overflow: "hidden", ...enterUp(frame, fps, 0, 30) }}>
          {/* Browser chrome (no real URL or credentials are ever shown) */}
          <div
            style={{
              height: CHROME_H,
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "0 20px",
              background: colors.navy800,
              borderBottom: `1px solid ${colors.hairline}`,
            }}
          >
            {["#F87171", "#FBBF24", "#34D399"].map((c) => (
              <div key={c} style={{ width: 14, height: 14, borderRadius: "50%", background: c, opacity: 0.85 }} />
            ))}
            <div
              style={{
                marginLeft: 18,
                flex: 1,
                height: 30,
                borderRadius: 8,
                background: colors.navy950,
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "0 14px",
                fontFamily: `"${fonts.latin}", sans-serif`,
                fontSize: 17,
                color: colors.textSubtle,
              }}
            >
              <Lock size={14} color={colors.textSubtle} />
              erpnext-demo · Al-Madina Auto Parts
            </div>
          </div>
          <div style={{ position: "relative", width: viewW, height: viewH, overflow: "hidden" }}>
            <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: origin }}>
              {file ? (
                <OffthreadVideo
                  src={staticFile(`recordings/${file}`)}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                  muted
                />
              ) : (
                <PendingRecording id={visual.recording_id} />
              )}
              {visual.highlights.map((h) => {
                const s = Math.round(h.at_s * fps);
                const e = Math.round((h.at_s + h.duration_s) * fps);
                const o = interpolate(frame, [s, s + 8, e - 8, e], [0, 1, 1, 0], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                });
                if (o <= 0) return null;
                return (
                  <div
                    key={`${h.at_s}-${h.rect.x}`}
                    style={{
                      position: "absolute",
                      left: `${h.rect.x * 100}%`,
                      top: `${h.rect.y * 100}%`,
                      width: `${h.rect.w * 100}%`,
                      height: `${h.rect.h * 100}%`,
                      border: `3px solid ${colors.cyan}`,
                      borderRadius: 12,
                      boxShadow: `0 0 0 9999px rgba(6,11,26,${0.45 * o}), 0 0 30px ${colors.cyan}88`,
                      opacity: o,
                    }}
                  >
                    {h.label ? (
                      <div
                        style={{
                          position: "absolute",
                          right: 0,
                          top: "100%",
                          marginTop: 10,
                          background: colors.cyan,
                          borderRadius: 10,
                          padding: "0 16px",
                          whiteSpace: "nowrap",
                        }}
                      >
                        <UrduText variant="urduCaption" color={colors.navy950} style={{ fontSize: 24, paddingBlock: 0 }}>
                          {h.label.ur}
                        </UrduText>
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          </div>
        </Card>
      </div>
    </SceneLayout>
  );
};
