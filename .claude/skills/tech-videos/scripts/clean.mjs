// node clean.mjs CLIP.mp4 [OUT.mp4]: takes Gemini's visible logo off a clip with github.com/GargantuaX/gemini-watermark-remover,
// installed from npm into ~/.local/share/gemini-watermark-remover and kept up to date. Runs on this Mac; nothing is uploaded. The sound is copied untouched.
// Without OUT the clip is replaced and the original kept beside it as CLIP.original.mp4. Google's invisible SynthID mark stays.
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import {execFileSync} from "node:child_process"; import {createRequire} from "node:module"; import {pathToFileURL} from "node:url";
const [,, src, dst] = process.argv; if (!src || !fs.existsSync(src)) { console.error("usage: node clean.mjs CLIP.mp4 [OUT.mp4]"); process.exit(1) }
const tool = path.join(os.homedir(), ".local/share/gemini-watermark-remover"), pkg = path.join(tool, "node_modules/@pilio/gemini-watermark-remover");
// Installs the library on the first run and takes its newest 1.x on every later one, so a fix for a changed logo arrives by
// itself. Offline, the installed version is used. --ignore-scripts: nothing in the packages runs while installing.
const version = () => { try { return JSON.parse(fs.readFileSync(path.join(pkg, "package.json"))).version } catch { return null } }, had = version();
fs.mkdirSync(tool, {recursive: true});
try { execFileSync("npm", ["install", "--prefix", tool, "--ignore-scripts", "--no-audit", "--no-fund", "--loglevel=error", "--fetch-retries=1", "@pilio/gemini-watermark-remover@^1", "sharp@^0.34.5", "playwright@^1.66.1"], {stdio: ["ignore", "ignore", "pipe"], timeout: 180000}) }
catch (e) { if (!version()) { console.error("Can't install the watermark library:", String(e.stderr || e.message)); process.exit(1) } console.error(`Couldn't check for a newer watermark library; using ${version()}`) }
console.log("gemini-watermark-remover", version(), had && had !== version() ? `(updated from ${had})` : "");
const orig = src.replace(/\.(\w+)$/, ".original.$1"), out = dst || src;
// A cleaned clip carries this tag: cleaning it again starts from its original. An untagged clip beside an older original is a new take.
const TAG = "gemini-logo-removed", cleaned = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format_tags=comment", "-of", "csv=p=0", src]).toString().trim() === TAG;
const from = !dst && cleaned && fs.existsSync(orig) ? orig : src;
const base = path.join(os.homedir(), ".cache/hyperframes/chrome/chrome-headless-shell"); // HyperFrames' test browser, never the owner's Chrome
const v = path.join(base, fs.readdirSync(base).filter(x => x.startsWith("mac")).sort((a, b) => a.localeCompare(b, undefined, {numeric: true})).pop());
const executablePath = path.join(v, fs.readdirSync(v)[0], "chrome-headless-shell");
const {chromium} = await import(pathToFileURL(createRequire(path.join(pkg, "x.js")).resolve("playwright").replace(/\.js$/, ".mjs"))); const launch = chromium.launch.bind(chromium);
chromium.launch = o => launch({...o, executablePath});
const {removeVideoWatermarkFromFile} = await import(pathToFileURL(path.join(pkg, JSON.parse(fs.readFileSync(path.join(pkg, "package.json"))).exports["./video"].import)));
const reuse = process.env.TOOL_OUTPUT; // for tests: the tool's own output, to skip its two minutes
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "clean-")), pic = reuse || path.join(dir, "v.mp4"), done = path.join(dir, "done.mp4");
if (!reuse) await removeVideoWatermarkFromFile(path.resolve(from), {outputPath: pic, pagePath: path.join(pkg, "dist/video-preview.html"), videoBitrate: 20e6, timeoutMs: 120000});
// The tool re-compresses the whole picture and relabels its colours, so only its repaired patch is laid over the original.
const probe = (f, k) => execFileSync("ffprobe", ["-v", "error", "-select_streams", "v", "-show_entries", "stream=" + k, "-of", "default=nk=1:nw=1", f]).toString().trim();
const W = +probe(from, "width"), H = +probe(from, "height"), len = +execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", from]);
const luma = (f, t) => execFileSync("ffmpeg", ["-v", "error", "-ss", String(t), "-i", f, "-frames:v", "1", "-vf", "extractplanes=y", "-f", "rawvideo", "-pix_fmt", "gray", "-"], {maxBuffer: 1 << 28});
const hits = new Uint8Array(W * H), at = [.1, .3, .5, .7, .9].map(x => x * len);
for (const t of at) { const p = luma(from, t), q = luma(pic, t); for (let i = 0; i < p.length; i++) if (p[i] - q[i] > 12) hits[i]++ }
// The logo is the densest spot of steady change; moving hands change too, but thinly. Slide a logo-sized window to find it.
const B = Math.round(W / 15), on = (x, y) => hits[y * W + x] >= 4; let best = [0, 0, 0];
for (let y = H >> 1; y + B <= H; y += 4) for (let x = W >> 1; x + B <= W; x += 4) { let c = 0; for (let j = y; j < y + B; j += 2) for (let i = x; i < x + B; i += 2) c += on(i, j); if (c > best[0]) best = [c, x, y] }
let x0 = W, x1 = 0, y0 = H, y1 = 0; for (let y = Math.max(0, best[2] - 8); y < Math.min(H, best[2] + B + 8); y++) for (let x = best[1] - 8; x < Math.min(W, best[1] + B + 8); x++) if (on(x, y)) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y) }
if (best[0] < 40 || x1 - x0 > W / 4 || y1 - y0 > W / 4) { console.error(`Can't place the logo (${x0}-${x1}, ${y0}-${y1}); nothing written. The tool's own output: ${pic}`); process.exit(1) }
const pad = 12, X = Math.max(0, x0 - pad) & ~1, Y = Math.max(0, y0 - pad) & ~1, w = Math.min(W - X, x1 - X + pad + 1) & ~1, h = Math.min(H - Y, y1 - Y + pad + 1) & ~1;
const tags = "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709", edge = `255*min(1,min(min(X+1,W-X),min(Y+1,H-Y))/8)`; // an 8 px soft edge
const cs = probe(from, "color_space"), known = !!cs && cs !== "unknown";
execFileSync("ffmpeg", ["-v", "error", "-y", "-i", from, "-i", pic, "-filter_complex",
  `[0:v]${tags}[a];[1:v]${tags},crop=${w}:${h}:${X}:${Y},format=yuva420p,geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='${edge}'[b];[a][b]overlay=${X}:${Y}:format=yuv420${known ? `,setparams=colorspace=${cs}:color_primaries=${probe(from, "color_primaries")}:color_trc=${probe(from, "color_transfer")}` : ""}[v]`,
  "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-metadata", "comment=" + TAG, done]);
const n = f => execFileSync("ffprobe", ["-v", "error", "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f]).toString().trim();
if (n(done) !== n(from)) { console.error(`Frames changed: ${n(from)} -> ${n(done)}; nothing written`); process.exit(1) }
if (!dst && from === src) {
  if (fs.existsSync(orig)) { let n = 1; while (fs.existsSync(orig.replace(/\.original\./, `.original-${n}.`))) n++; fs.renameSync(orig, orig.replace(/\.original\./, `.original-${n}.`)) } // the last take's original is kept too
  fs.copyFileSync(src, orig);
}
fs.copyFileSync(done, out); fs.rmSync(dir, {recursive: true}); console.log(out, "cleaned,", n(out), `frames, logo was at ${x0}-${x1}, ${y0}-${y1}`);
