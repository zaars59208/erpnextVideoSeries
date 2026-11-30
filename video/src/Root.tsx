import { Composition, Still } from "remotion";
import { BrandBoard } from "./compositions/BrandBoard";
import { SERIES_OPENER_FRAMES, SeriesOpener } from "./compositions/SeriesOpener";
import galleryProps from "./fixtures/scene-gallery.props.json";
import { calculateLessonMetadata, LessonVideo } from "./lesson/LessonVideo";
import type { LessonProps } from "./lesson/types";
import "./theme/fonts";
import { layout } from "./theme/tokens";

/**
 * Composition registry.
 *  - Lesson: a full episode. Default props are the scene gallery fixture
 *    (content/fixtures/scene-gallery.json); real lessons are rendered with
 *    `--props=<render-props.json>` produced by `evf timeline`.
 *  - SeriesOpener / BrandBoard: brand assets.
 */
export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Lesson"
      component={LessonVideo}
      defaultProps={galleryProps as unknown as LessonProps}
      calculateMetadata={calculateLessonMetadata}
      durationInFrames={1}
      fps={layout.fps}
      width={layout.width}
      height={layout.height}
    />
    <Composition
      id="SeriesOpener"
      component={SeriesOpener}
      durationInFrames={SERIES_OPENER_FRAMES}
      fps={layout.fps}
      width={layout.width}
      height={layout.height}
    />
    <Still id="BrandBoard" component={BrandBoard} width={layout.width} height={layout.height} />
  </>
);
