// Remotion CLI configuration. Rendering runs in GitHub Actions only.
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
Config.setPixelFormat("yuv420p"); // maximum player/YouTube compatibility
Config.setOverwriteOutput(true);
// Chrome needs to load Google Fonts (Inter, Noto Nastaliq Urdu) during render.
Config.setDelayRenderTimeoutInMilliseconds(60_000);
