import { AbsoluteFill, type CalculateMetadataFunction, Html5Audio, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Background } from "../components/Background";
import { SERIES_OPENER_FRAMES, SeriesOpener } from "../compositions/SeriesOpener";
import { LessonHeader, ProgressIndicator } from "../overlays/LessonChrome";
import { LowerThird } from "../overlays/LowerThird";
import { SubtitleOverlay } from "../overlays/SubtitleOverlay";
import { SceneRenderer } from "../scenes/SceneRenderer";
import { colors } from "../theme/tokens";
import { LessonProvider, SceneProvider } from "./context";
import { planLowerThirds } from "./glossary";
import { SceneFrame } from "./SceneFrame";
import type { LessonProps } from "./types";

/** Lesson audio lives at video/public/lessons/<lesson_id>/audio/<file> (Phase 6 puts it there). */
const audioSrc = (lessonId: string, file: string) => staticFile(`lessons/${lessonId}/audio/${file}`);

const FINAL_FADE = 18;

/**
 * The whole episode, driven entirely by RenderProps (lesson + timeline):
 * series opener -> scenes (each with its narration) -> overlays.
 */
export const LessonVideo: React.FC<LessonProps> = (props) => {
  const { lesson, timeline } = props;
  const frame = useCurrentFrame();

  if (timeline.opener_frames !== 0 && timeline.opener_frames !== SERIES_OPENER_FRAMES) {
    throw new Error(
      `timeline.opener_frames=${timeline.opener_frames} but SeriesOpener is ${SERIES_OPENER_FRAMES} frames - update OPENER_S in src/evf/timeline.py`,
    );
  }
  if (timeline.scenes.length !== lesson.scenes.length) {
    throw new Error("timeline and lesson have a different number of scenes");
  }

  const lowerThirds = planLowerThirds(lesson, timeline);
  const finalFade = interpolate(frame, [timeline.total_frames - FINAL_FADE, timeline.total_frames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <LessonProvider value={props}>
      <AbsoluteFill style={{ backgroundColor: colors.navy950 }}>
        <Background />

        {timeline.scenes.map((timing, index) => {
          const scene = lesson.scenes[index];
          if (!scene || scene.scene_id !== timing.scene_id) {
            throw new Error(`timeline scene ${timing.scene_id} does not match lesson order`);
          }
          const isLast = index === timeline.scenes.length - 1;
          return (
            <Sequence
              key={timing.scene_id}
              from={timing.start_frame}
              durationInFrames={timing.duration_frames}
              name={`${index + 1}. ${scene.visual.template} · ${timing.scene_id}`}
            >
              <SceneProvider value={{ scene, timing, index }}>
                <SceneFrame transition={scene.transition_in} durationInFrames={timing.duration_frames} exit={!isLast}>
                  <SceneRenderer visual={scene.visual} />
                </SceneFrame>
                {lowerThirds
                  .filter((lt) => lt.sceneIndex === index)
                  .map((lt) => (
                    <Sequence key={lt.term} from={lt.from} durationInFrames={lt.durationInFrames} name={`Glossary · ${lt.term}`}>
                      <LowerThird term={lt.term} explanation={lt.explanation} durationInFrames={lt.durationInFrames} />
                    </Sequence>
                  ))}
                {timing.audio_file ? (
                  <Sequence from={timing.audio_start_frame} name="Narration">
                    <Html5Audio src={audioSrc(lesson.lesson_id, timing.audio_file)} />
                  </Sequence>
                ) : null}
              </SceneProvider>
            </Sequence>
          );
        })}

        <LessonHeader />
        <ProgressIndicator />
        <SubtitleOverlay />

        {timeline.opener_frames > 0 ? (
          <Sequence durationInFrames={timeline.opener_frames} name="Series opener">
            <SeriesOpener />
          </Sequence>
        ) : null}

        <AbsoluteFill style={{ backgroundColor: "black", opacity: finalFade, pointerEvents: "none" }} />
      </AbsoluteFill>
    </LessonProvider>
  );
};

/** Duration, fps and size come from the timeline, so audio length drives the video length. */
export const calculateLessonMetadata: CalculateMetadataFunction<LessonProps> = ({ props }) => ({
  durationInFrames: props.timeline.total_frames,
  fps: props.timeline.fps,
  width: props.timeline.width,
  height: props.timeline.height,
});
