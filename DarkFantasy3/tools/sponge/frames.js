// frames.js : cut a time window of a gameplay clip into numbered frames + contact sheets, for frame-counting
// a feel pattern (Quality Library, skills/roblox-craft/references/quality-library.md "How to sponge").
//
//   node tools/sponge/frames.js <clip.mp4> --at 12.4 [--before 0.5] [--after 1.5] [options]
//   node tools/sponge/frames.js <clip.mp4> --from 12 --to 14 [options]
//   node tools/sponge/frames.js <clip.mp4> --probe
//
// Options: --fps 30 (sample rate; 60 for sub-33 ms detail) --out <dir> (default <clip>_sponge_<from>-<to>)
//          --cols 6 --rows 4 (frames per contact sheet) --width 320 (sheet thumbnail width px)
//          --crop x,y,w,h (source px: cut the game viewport out of a window recording before anything else)
//          --font <ttf> (stamp font; default per OS in FONTS)
// Writes <out>/frames/0001.png.. (full size, for bounding-box measuring), <out>/sheet_01.png.. (thumbnails stamped
// with frame number + clip time), <out>/frames.txt (frame -> time). One frame = 1000/fps ms: count frames between
// two events and multiply. Plain Node, no dependencies; ffmpeg from the FFMPEG env var or PATH.
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const FFMPEG = process.env.FFMPEG || "ffmpeg";
const FFPROBE = process.env.FFPROBE || "ffprobe";
// drawtext needs an explicit font file on Windows (the ffmpeg build has no fontconfig default there).
const FONTS = { win32: "C:/Windows/Fonts/arial.ttf", darwin: "/System/Library/Fonts/Supplemental/Arial.ttf", linux: "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf" };

function parseArgs(argv) {
	const args = { clip: null, font: FONTS[process.platform], fps: 30, cols: 6, rows: 4, width: 320, before: 0.5, after: 1.5 };
	for (let i = 0; i < argv.length; i++) {
		const a = argv[i];
		if (!a.startsWith("--")) { args.clip = a; continue; }
		const key = a.slice(2);
		if (key === "probe") { args.probe = true; continue; }
		const value = argv[++i];
		args[key] = ["out", "font", "crop"].includes(key) ? value : Number(value);
	}
	return args;
}

function probe(clip) {
	const json = execFileSync(FFPROBE, ["-v", "error", "-select_streams", "v:0", "-show_entries",
		"stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", clip], { encoding: "utf8" });
	const info = JSON.parse(json);
	const s = info.streams[0];
	const [num, den] = s.r_frame_rate.split("/").map(Number);
	return { width: s.width, height: s.height, fps: num / den, frames: Number(s.nb_frames), duration: Number(info.format.duration) };
}

function windowOf(args) {
	if (args.at !== undefined) return { from: Math.max(0, args.at - args.before), to: args.at + args.after };
	if (args.from !== undefined && args.to !== undefined) return { from: args.from, to: args.to };
	throw new Error("give --at <s> or --from <s> --to <s> (or --probe)");
}

function run(args) {
	if (!args.clip || !fs.existsSync(args.clip)) throw new Error(`clip not found: ${args.clip}`);
	const info = probe(args.clip);
	if (args.probe) { console.log(info); return; }

	const { from, to } = windowOf(args);
	const out = path.resolve(args.out || `${args.clip.replace(/\.[^.]+$/, "")}_sponge_${from.toFixed(2)}-${to.toFixed(2)}`);
	const framesDir = path.join(out, "frames");
	fs.rmSync(out, { recursive: true, force: true });
	fs.mkdirSync(framesDir, { recursive: true });

	const [cx, cy, cw, ch] = args.crop ? args.crop.split(",") : [];
	const crop = args.crop ? `crop=${cw}:${ch}:${cx}:${cy},` : ""; // ffmpeg order is w:h:x:y
	// Accurate seek (-ss after -i) so frame 1 is the first frame at or after `from`.
	execFileSync(FFMPEG, ["-y", "-loglevel", "error", "-i", args.clip, "-ss", String(from), "-to", String(to),
		"-vf", `${crop}fps=${args.fps}`, path.join(framesDir, "%04d.png")], { stdio: "inherit" });
	const files = fs.readdirSync(framesDir).filter((f) => f.endsWith(".png")).sort();

	const msPer = 1000 / args.fps;
	const lines = files.map((f, i) => `${f}\tt=${(from + i / args.fps).toFixed(3)}s\t+${Math.round(i * msPer)}ms`);
	fs.writeFileSync(path.join(out, "frames.txt"), `# ${args.clip} @ ${args.fps} fps (${msPer.toFixed(1)} ms/frame)\n${lines.join("\n")}\n`);

	// Stamp "#n  t" on each thumbnail, then tile cols x rows per sheet.
	const fontfile = args.font.replace(/\\/g, "/").replace(/:/g, "\\:");
	const stamp = `drawtext=fontfile='${fontfile}':text='#%{eif\\:n+1\\:d}  %{eif\\:${Math.round(from * 1000)}+n*${msPer.toFixed(4)}\\:d}ms':`
		+ "x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4";
	execFileSync(FFMPEG, ["-y", "-loglevel", "error", "-framerate", String(args.fps), "-i", path.join(framesDir, "%04d.png"),
		"-vf", `scale=${args.width}:-2,${stamp},tile=${args.cols}x${args.rows}:padding=4:margin=4:color=0x202020`,
		"-fps_mode", "passthrough", path.join(out, "sheet_%02d.png")], { stdio: "inherit" });
	const sheets = fs.readdirSync(out).filter((f) => f.startsWith("sheet_")).length;

	console.log(`${args.clip}: ${info.width}x${info.height} @ ${info.fps.toFixed(2)} fps, ${info.duration.toFixed(2)} s`);
	console.log(`window ${from.toFixed(3)}-${to.toFixed(3)} s -> ${files.length} frames @ ${args.fps} fps (${msPer.toFixed(1)} ms each)`);
	console.log(`${sheets} contact sheet(s) of ${args.cols}x${args.rows} in ${out}`);
}

try { run(parseArgs(process.argv.slice(2))); } catch (e) { console.error(`frames.js: ${e.message}`); process.exit(1); }
