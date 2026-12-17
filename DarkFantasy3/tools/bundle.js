// Turns a folder of .luau/.lua files into one Luau bundle that creates or updates every script at
// its Studio path (used by push.js and install.js - the one source of truth for the mapping).
//   <Service>/<Folder>/.../Name.luau         ModuleScript   (.server.luau Script, .client.luau LocalScript)
//   <...>/Name/init[.server|.client].luau      the script Name ITSELF; its siblings become its children
//   a folder holding default.project.json with tree.$path = <sub>  is built from <sub> (wally packages)
// Parents are always written before children, so a ModuleScript that has children works.
// Every folder is created even when empty; nothing is ever deleted.
const fs = require('fs'), path = require('path');

const SCRIPT = /^(.*?)(\.server|\.client)?\.luau?$/;

// [{ segs: ["ReplicatedStorage", "Packages"], name, cls, src, file }] plus { segs, dir: true } per folder
// (so empty Services/Controllers folders exist in Studio too)
function collect(dir, segs = []) {
  const out = [];
  const project = path.join(dir, 'default.project.json');
  if (segs.length && fs.existsSync(project)) {
    const sub = JSON.parse(fs.readFileSync(project, 'utf8')).tree?.$path;
    if (sub) return collectAs(path.join(dir, sub), segs.slice(0, -1), segs[segs.length - 1]);
  }
  for (const f of fs.readdirSync(dir).sort()) {
    const p = path.join(dir, f);
    if (fs.statSync(p).isDirectory()) { out.push({ segs: [...segs, f], dir: true }, ...collect(p, [...segs, f])); continue; }
    const m = f.match(SCRIPT);
    if (!m || f.endsWith('.spec.lua') || f.endsWith('.spec.luau')) continue;
    const cls = m[2] === '.server' ? 'Script' : m[2] === '.client' ? 'LocalScript' : 'ModuleScript';
    const src = fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n');
    if (m[1] === 'init') {
      if (!segs.length) throw new Error('init file at the root: ' + p);
      out.push({ segs: segs.slice(0, -1), name: segs[segs.length - 1], cls, src, file: p });
    } else {
      out.push({ segs, name: m[1], cls, src, file: p });
    }
  }
  return out;
}

// A path (file or folder) that becomes the instance `name` under `segs`.
function collectAs(p, segs, name) {
  if (fs.statSync(p).isDirectory()) return collect(p, [...segs, name]);
  const m = path.basename(p).match(SCRIPT);
  const cls = m[2] === '.server' ? 'Script' : m[2] === '.client' ? 'LocalScript' : 'ModuleScript';
  return [{ segs, name, cls, src: fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n'), file: p }];
}

// The shortest long bracket (4+ '=') whose closer never appears in src.
function bracket(src) {
  let eq = '====';
  while (src.includes(']' + eq + ']')) eq += '=';
  return ['[' + eq + '[\n', ']' + eq + ']'];
}

const PRELUDE =
  'local log = {}\n' +
  'local function at(segs) local n = game for i, s in segs do local c = n:FindFirstChild(s) if not c then c = i == 1 and game:GetService(s) or Instance.new("Folder") c.Name = s c.Parent = n end n = c end return n end\n' +
  'local function put(segs, name, cls, src)\n' +
  '\tlocal parent = at(segs)\n' +
  '\tlocal s = parent:FindFirstChild(name)\n' +
  '\tif s and s.ClassName == "Folder" then local n = Instance.new(cls) n.Name = name for _, c in s:GetChildren() do c.Parent = n end s:Destroy() n.Parent = parent s = n end\n' +
  '\tif s and s.ClassName ~= cls then error("class clash " .. s:GetFullName()) end\n' +
  '\tif not s then s = Instance.new(cls) s.Name = name s.Parent = parent end\n' +
  '\tlocal f, e = loadstring(src) if not f then table.insert(log, "SYNTAX " .. name .. ": " .. e) end\n' +
  '\ts.Source = src\n' +
  '\ttable.insert(log, s:GetFullName())\n' +
  'end\n';

// entries -> Luau source: `return function() ... return log end`; `tail` = extra Luau run after the scripts
// (it may table.insert(log, ...)).
function render(entries, tail = '') {
  entries = [...entries].sort((a, b) => a.segs.length - b.segs.length);
  let out = 'return function()\n' + PRELUDE;
  for (const e of entries) {
    const segs = '{' + e.segs.map(s => JSON.stringify(s)).join(',') + '}';
    if (e.dir) { out += `at(${segs})\n`; continue; }
    const [open, close] = bracket(e.src);
    out += `put(${segs}, ${JSON.stringify(e.name)}, "${e.cls}", ${open}${e.src}${close})\n`;
  }
  return out + tail + 'return table.concat(log, string.char(10))\nend\n';
}

module.exports = { collect, render, bracket };
