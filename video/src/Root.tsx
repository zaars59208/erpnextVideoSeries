import { Composition, Still } from "remotion";
import { BrandBoard } from "./compositions/BrandBoard";
import { SERIES_OPENER_FRAMES, SeriesOpener } from "./compositions/SeriesOpener";
import "./theme/fonts";
import { layout } from "./theme/tokens";

/**
 * Composition registry.
 * Phase 1: brand assets (opener + brand board).
 * Phase 2 adds the data-driven `Lesson` composition fed by RenderProps JSON.
 */
export const RemotionRoot: React.FC = () => (
  <>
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
