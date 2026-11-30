import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadNastaliq } from "@remotion/google-fonts/NotoNastaliqUrdu";

/**
 * Fonts are loaded once at module import. Remotion waits for them before
 * rendering any frame, so Urdu text never renders in a fallback font.
 *
 * Noto Nastaliq Urdu and Inter are both SIL Open Font License 1.1.
 */
export const inter = loadInter("normal", {
  weights: ["500", "600", "700", "800"],
  subsets: ["latin", "latin-ext"],
});

export const nastaliq = loadNastaliq("normal", {
  weights: ["400", "500", "600", "700"],
  subsets: ["arabic", "latin"],
});

export const mono = loadMono("normal", { weights: ["400", "600"], subsets: ["latin"] });
