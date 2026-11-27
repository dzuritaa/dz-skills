// Capture web pages for a parallax plan: a screenshot per shot plus the boxes of chosen
// elements, so layers come from the DOM instead of being picked by eye.
//
// Usage: node capture_web.mjs <spec.json> <project_dir>
//
// spec.json: { "width": 1920, "height": 1080, "scale": 2, "shots": [
//   { "id": "home", "url": "http://localhost:8000/", "wait": 800, "scrollY": 0,
//     "hide": [".cookie-banner"], "click": [], "selectors": { "hero": "h1", "cta": ".btn-primary" } } ] }
//
// Writes <project>/shots/<id>.png (width*scale x height*scale) and <project>/shots/<id>.boxes.json:
// { "<name>": [x0, y0, x1, y1] } in composition pixels, ready for plan.json "box".
// A selector that matches nothing or lies outside the viewport is reported and skipped.
// Playwright is resolved from $DZ_PLAYWRIGHT (a folder containing node_modules), the
// project, or ~/.cache/dz-cook; install once with:
//   npm i --prefix ~/.cache/dz-cook playwright@1.63.0 && npx --prefix ~/.cache/dz-cook playwright install chromium
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";

function loadPlaywright(project) {
  const bases = [process.env.DZ_PLAYWRIGHT, project, join(homedir(), ".cache", "dz-cook")].filter(Boolean);
  for (const base of bases) {
    const pkg = join(resolve(base), "package.json");
    try {
      return createRequire(existsSync(pkg) ? pkg : join(resolve(base), "noop.js"))("playwright");
    } catch {
      /* try the next base */
    }
  }
  throw new Error("playwright not found; see the install line at the top of capture_web.mjs");
}

const [specPath, projectArg] = process.argv.slice(2);
if (!specPath || !projectArg) {
  console.error("usage: node capture_web.mjs <spec.json> <project_dir>");
  process.exit(2);
}
const project = resolve(projectArg);
const spec = JSON.parse(readFileSync(specPath, "utf8"));
const W = spec.width ?? 1920;
const H = spec.height ?? 1080;
const scale = spec.scale ?? 2;
const { chromium } = loadPlaywright(project);
mkdirSync(join(project, "shots"), { recursive: true });

const browser = await chromium.launch();
let failed = 0;
try {
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
  for (const shot of spec.shots) {
    const page = await ctx.newPage();
    await page.goto(shot.url, { waitUntil: "networkidle" });
    for (const sel of shot.click ?? []) await page.click(sel);
    if (shot.hide?.length) await page.addStyleTag({ content: `${shot.hide.join(",")}{visibility:hidden!important}` });
    if (shot.scrollY) await page.evaluate((y) => window.scrollTo(0, y), shot.scrollY);
    await page.waitForTimeout(shot.wait ?? 500);
    const boxes = {};
    for (const [name, sel] of Object.entries(shot.selectors ?? {})) {
      const el = await page.$(sel);
      const b = el && (await el.boundingBox());
      if (!b) {
        console.warn(`${shot.id}/${name}: "${sel}" matched nothing visible`);
        failed++;
        continue;
      }
      const box = [Math.max(0, b.x), Math.max(0, b.y), Math.min(W, b.x + b.width), Math.min(H, b.y + b.height)].map((v) => Math.round(v));
      if (box[2] <= box[0] || box[3] <= box[1]) {
        console.warn(`${shot.id}/${name}: "${sel}" is outside the viewport`);
        failed++;
        continue;
      }
      boxes[name] = box;
    }
    const png = join(project, "shots", `${shot.id}.png`);
    await page.screenshot({ path: png });
    writeFileSync(join(project, "shots", `${shot.id}.boxes.json`), JSON.stringify(boxes, null, 1));
    console.log(`${shot.id}: ${png} (${W * scale}x${H * scale}), ${Object.keys(boxes).length} boxes`);
    await page.close();
  }
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);
