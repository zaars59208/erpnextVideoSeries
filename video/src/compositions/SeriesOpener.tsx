import {
  AbsoluteFill,
  interpolate,
  Sequence,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ErpNextLogo, WebPenterLogo } from "../brand/Logos";
import { AccentLine } from "../components/AccentLine";
import { Background } from "../components/Background";
import { enterUp, fadeOut } from "../components/motion";
import { LatinText, UrduText } from "../components/Text";
import { colors, motion } from "../theme/tokens";

export const SERIES_OPENER_FRAMES = 210; // 7 s @ 30 fps
const IDENT_END = 96;
const TITLE_START = 90;

/**
 * Series opener used at the start of every episode.
 *  Act 1 (0-3.2 s): WebPenter producer ident.
 *  Act 2 (3-7 s):   course title card identifying the subject (ERPNext).
 * The two marks never share the screen (Frappe trademark policy: no combined
 * lockups, no implied endorsement).
 */
export const SeriesOpener: React.FC = () => {
  const frame = useCurrentFrame();
  const intro = interpolate(frame, [0, 14], [0, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: colors.navy950 }}>
      <AbsoluteFill style={{ opacity: intro * fadeOut(frame, SERIES_OPENER_FRAMES, 10) }}>
        <Background intensity={interpolate(frame, [0, 40], [0.4, 1], { extrapolateRight: "clamp" })} />
        <Sequence durationInFrames={IDENT_END} name="WebPenter ident">
          <ProducerIdent />
        </Sequence>
        <Sequence from={TITLE_START} name="Course title">
          <CourseTitle />
        </Sequence>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const ProducerIdent: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tile = spring({ frame: frame - 8, fps, config: motion.springSoft });
  const sweep = interpolate(frame, [30, 62], [-120, 220], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const exit = fadeOut(frame, IDENT_END, 14);
  const exitScale = interpolate(exit, [0, 1], [0.96, 1]);
  const SIZE = 220;

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "center",
        opacity: exit,
        transform: `scale(${exitScale})`,
        filter: `blur(${interpolate(exit, [0, 1], [6, 0])}px)`,
      }}
    >
      <div style={{ position: "relative", width: SIZE, height: SIZE }}>
        {/* Producer halo in WebPenter green */}
        <div
          style={{
            position: "absolute",
            inset: -SIZE * 0.6,
            borderRadius: "50%",
            background: `radial-gradient(circle, ${colors.webpenterGreen} 0%, transparent 62%)`,
            opacity: 0.28 * tile,
            filter: "blur(30px)",
          }}
        />
        <div
          style={{
            position: "relative",
            width: SIZE,
            height: SIZE,
            borderRadius: SIZE * 0.18,
            overflow: "hidden",
            opacity: tile,
            transform: `scale(${interpolate(tile, [0, 1], [0.86, 1])})`,
            boxShadow: "0 40px 90px rgba(0,0,0,0.5)",
          }}
        >
          <WebPenterLogo size={SIZE} />
          {/* Light sweep across the tile */}
          <div
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              width: "45%",
              left: `${sweep}%`,
              background:
                "linear-gradient(100deg, transparent 0%, rgba(255,255,255,0.38) 50%, transparent 100%)",
              transform: "skewX(-18deg)",
            }}
          />
        </div>
      </div>
      <div style={{ height: 48 }} />
      <div style={enterUp(frame, fps, 22, 30)}>
        <LatinText variant="h1" style={{ fontWeight: 800, letterSpacing: -1 }}>
          WebPenter
        </LatinText>
      </div>
      <div style={{ ...enterUp(frame, fps, 32, 20), marginTop: 6 }}>
        <UrduText variant="urduCaption" color={colors.textMuted}>
          پیش کرتے ہیں
        </UrduText>
      </div>
    </AbsoluteFill>
  );
};

const CourseTitle: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const logo = spring({ frame: frame - 4, fps, config: motion.springSoft });

  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          opacity: logo,
          transform: `translateY(${interpolate(logo, [0, 1], [30, 0])}px) scale(${interpolate(logo, [0, 1], [0.82, 1])})`,
          filter: "drop-shadow(0 24px 50px rgba(0,137,255,0.35))",
        }}
      >
        <ErpNextLogo size={150} />
      </div>
      <div style={{ height: 36 }} />
      <div style={enterUp(frame, fps, 12, 36)}>
        <LatinText variant="display">ERPNext</LatinText>
      </div>
      <div style={{ height: 22 }} />
      <AccentLine width={560} delay={20} />
      <div style={{ ...enterUp(frame, fps, 24, 30), marginTop: 10 }}>
        <UrduText variant="urduDisplay">اردو کورس</UrduText>
      </div>
      <div style={enterUp(frame, fps, 34, 20)}>
        <UrduText variant="urduCaption" color={colors.textMuted}>
          بنیاد سے مہارت تک — مکمل عملی تربیت
        </UrduText>
      </div>
      <div style={{ position: "absolute", bottom: 64, ...enterUp(frame, fps, 46, 12) }}>
        <LatinText variant="caption" color={colors.textSubtle}>
          Produced by WebPenter
        </LatinText>
      </div>
    </AbsoluteFill>
  );
};
