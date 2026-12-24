// Renders REG code-route slides (composition "RegSlide") to PNG. Bundles once, renders every slide.
// Usage (from skills/reg/renderer/): node render-stills.mjs <job.json>
// job.json: { "slides": [ { "props": {...RegSlideProps}, "out": "C:/abs/path/slide-01.png" } ] }
import path from "node:path";
import fs from "node:fs";
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";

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
try {
  const browserExecutable = process.env.REMOTION_BROWSER_EXECUTABLE || null;
  for (const item of job.slides) {
    const composition = await selectComposition({ serveUrl, id: "RegSlide", inputProps: item.props, browserExecutable });
    fs.mkdirSync(path.dirname(item.out), { recursive: true });
    await renderStill({ composition, serveUrl, output: item.out, inputProps: item.props, imageFormat: "png", browserExecutable });
    console.log(`rendered ${item.out}`);
  }
} finally {
  // Each bundle is about 40 MB in the temp folder; Remotion never removes it.
  fs.rmSync(serveUrl, { recursive: true, force: true });
}
