// clip.js <spec.json> : cuts raw recordings into one 1080x1920 TikTok clip with burned-in captions.
// Spec: {
//   "out": "clips/sahe_01.mp4",
//   "segments": [{ "src": "raw/a.mp4", "from": 2, "to": 6, "speed": 1, "zoom": 1, "x": 0.5, "box": [x, y, w, h] }],
//   "captions": [{ "from": 0, "to": 1.6, "text": "POV: the zombie woke up", "pos": "top" | "mid" | "bottom" }],
//   "style": { "font": "Arial", "size": 64, "outline": 4, "marginV": 420, "upper": false, "pop": false },  (optional overrides)
//   "audio": "beat.mp3"  (optional: muxed in for a review copy; posted clips stay silent, the sound is added in-app)
//   "transition": { "type": "fade", "duration": 0.3 }  (optional ffmpeg xfade between segments; a segment's "tx" overrides the type)
// }
// box = the game viewport inside the raw window recording (source pixels), applied before the 9:16 crop.
// x = horizontal centre of the 9:16 crop (0 left .. 1 right). zoom > 1 punches in. Audio is dropped:
// the trending sound is added in the TikTok app.
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const W = 1080, H = 1920, FPS = 60;
const DEFAULT_STYLE = { font: "Impact", size: 104, outline: 7, marginV: 260, upper: true, pop: true };
const ALIGN = { top: 8, mid: 5, bottom: 2 };

const specPath = path.resolve(process.argv[2]);
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
const base = path.dirname(specPath);
const STYLE = { ...DEFAULT_STYLE, ...spec.style };
const work = fs.mkdtempSync(path.join(require("os").tmpdir(), "clip-"));
const ff = (args) => execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...args], { cwd: work, stdio: "inherit" });

function segmentFilter(s) {
	const parts = [];
	if (s.box) parts.push(`crop=${s.box[2]}:${s.box[3]}:${s.box[0]}:${s.box[1]}`);
	const zoom = s.zoom || 1;
	const x = s.x ?? 0.5;
	parts.push(`crop=ih*9/16/${zoom}:ih/${zoom}:(iw-ih*9/16/${zoom})*${x}:(ih-ih/${zoom})/2`);
	parts.push(`setpts=PTS/${s.speed || 1}`, `scale=${W}:${H}:flags=lanczos`, `fps=${FPS}`, "setsar=1");
	return parts.join(",");
}

function cutSegments() {
	const list = spec.segments.map((s, i) => {
		const name = `seg${i}.mp4`;
		ff(["-ss", String(s.from), "-to", String(s.to), "-i", path.resolve(base, s.src),
			"-vf", segmentFilter(s), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", name]);
		return `file '${name}'`;
	});
	if (!spec.transition) {
		fs.writeFileSync(path.join(work, "list.txt"), list.join("\n"));
		ff(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "joined.mp4"]);
		return;
	}
	// xfade chain: each segment overlaps the previous by the transition length
	const d = spec.transition.duration;
	const inputs = spec.segments.flatMap((_, i) => ["-i", `seg${i}.mp4`]);
	const chain = [];
	let label = "[0:v]", end = segLength(spec.segments[0]);
	spec.segments.slice(1).forEach((s, i) => {
		const out = `[x${i}]`;
		chain.push(`${label}[${i + 1}:v]xfade=transition=${s.tx || spec.transition.type}:duration=${d}:offset=${(end - d).toFixed(3)}${out}`);
		label = out;
		end += segLength(s) - d;
	});
	ff([...inputs, "-filter_complex", chain.join(";"), "-map", label, "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "joined.mp4"]);
}

const segLength = (s) => (s.to - s.from) / (s.speed || 1);

const stamp = (t) => {
	const cs = Math.round(t * 100);
	const h = Math.floor(cs / 360000), m = Math.floor(cs / 6000) % 60, s = Math.floor(cs / 100) % 60;
	return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(cs % 100).padStart(2, "0")}`;
};

function writeCaptions() {
	const styles = Object.entries(ALIGN).map(([name, a]) =>
		`Style: ${name},${STYLE.font},${STYLE.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,${STYLE.outline},3,${a},60,60,${STYLE.marginV},1`);
	const events = (spec.captions || []).map((c) =>
		// pop-in: start at 70% and spring to 100% over 120 ms
		`Dialogue: 0,${stamp(c.from)},${stamp(c.to)},${c.pos || "top"},,0,0,0,,${STYLE.pop ? "{\\fscx70\\fscy70\\t(0,120,\\fscx100\\fscy100)}" : ""}${STYLE.upper ? c.text.toUpperCase() : c.text}`);
	fs.writeFileSync(path.join(work, "caps.ass"), [
		"[Script Info]", "ScriptType: v4.00+", `PlayResX: ${W}`, `PlayResY: ${H}`, "",
		"[V4+ Styles]",
		"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
		...styles, "",
		"[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
		...events,
	].join("\n"));
}

cutSegments();
writeCaptions();
const out = path.resolve(base, spec.out);
fs.mkdirSync(path.dirname(out), { recursive: true });
const audio = spec.audio ? ["-i", path.resolve(base, spec.audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"] : [];
ff(["-i", "joined.mp4", ...audio, "-vf", "ass=caps.ass", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]);
fs.rmSync(work, { recursive: true, force: true });
console.log("wrote", out);
