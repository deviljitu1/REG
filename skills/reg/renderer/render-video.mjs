// Renders a 9:16 animated Reel (composition "RegReel") to H.264 MP4 via Remotion.
// Usage (from skills/reg/renderer/ or anywhere): node render-video.mjs <job.json>
// job.json: { "props": {...RegReelProps}, "out": "C:/abs/path/video.mp4" }
import path from "node:path";
import fs from "node:fs";
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";

const studio = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const modules = path.join(studio, "node_modules");
const serveUrl = await bundle({
  entryPoint: path.join(studio, "src", "index.ts"),
  webpackOverride: (config) => ({
    ...config,
    resolve: { ...config.resolve, modules: [modules, ...(config.resolve?.modules ?? ["node_modules"])] },
    resolveLoader: { ...config.resolveLoader, modules: [modules, ...(config.resolveLoader?.modules ?? ["node_modules"])] },
  }),
});
const browserExecutable = process.env.REMOTION_BROWSER_EXECUTABLE || null;
const composition = await selectComposition({ serveUrl, id: "RegReel", inputProps: job.props, browserExecutable });
fs.mkdirSync(path.dirname(job.out), { recursive: true });
await renderMedia({
  composition,
  serveUrl,
  codec: "h264",
  pixelFormat: "yuv420p",
  outputLocation: job.out,
  inputProps: job.props,
  browserExecutable,
});
console.log(`rendered ${job.out}`);
