// tools/check.js - verify src/ before a push. `node tools/check.js [--verbose] [--parser=stylua]`
// 1. lint/parse every .luau (selene; StyLua parse-only when selene can't run)
// 2. every require() path that resolves into src/ exists (case-sensitive), every Net.Get bridge is declared
//    in a Shared/Config module's Bridges list (the union Net registers)
// 3. the taste lint: Preston's static-checkable rules, kept as data in tools/taste_rules.js (FAIL / WARN / INFO)
// Exits 1 when any check FAILs. No npm deps.
const fs = require('fs'), path = require('path'), os = require('os'), { spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '..'), SRC = path.join(ROOT, 'src');
const VENDORED = ['ReplicatedStorage/Packages/', 'ServerStorage/ServerPackages/']; // BridgeNet2, Icon, Cmdr, ProfileStore...
const CONFIG_DIR = 'ReplicatedStorage/Shared/Config';
const args = process.argv.slice(2), verbose = args.includes('--verbose');
const forcedParser = (args.find(a => a.startsWith('--parser=')) || '').slice(9);

const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap(e =>
  e.isDirectory() ? walk(path.join(dir, e.name)) : e.name.endsWith('.luau') ? [path.join(dir, e.name)] : []);
const rel = (abs) => path.relative(SRC, abs).split(path.sep).join('/');
const isVendored = (r) => VENDORED.some(v => r.startsWith(v));
const files = walk(SRC).map(abs => ({ abs, rel: rel(abs) }));
for (const f of files) { f.vendored = isVendored(f.rel); f.text = fs.readFileSync(f.abs, 'utf8'); Object.assign(f, lex(f.text)); }
const game = files.filter(f => !f.vendored);
const results = []; // { name, ok, detail }
const problems = []; // printed before the table
const fail = (msg) => problems.push(msg);

// Strips comments (keeping newlines and strings) and flags which lines hold code.
function lex(src) {
  let out = '', i = 0, line = 0;
  const code = new Set();
  const longEnd = (at) => { const m = /^\[(=*)\[/.exec(src.slice(at, at + 64)); return m && { open: m[0].length, close: ']' + m[1] + ']' }; };
  const emit = (s, isCode) => { for (const ch of s) { if (ch === '\n') line++; else if (isCode && !/\s/.test(ch)) code.add(line); } };
  while (i < src.length) {
    const c = src[i];
    if (c === '-' && src[i + 1] === '-') {
      const lb = longEnd(i + 2);
      let end = lb ? src.indexOf(lb.close, i + 2 + lb.open) : src.indexOf('\n', i);
      end = end < 0 ? src.length : lb ? end + lb.close.length : end;
      const body = src.slice(i, end);
      out += body.replace(/[^\n]/g, ' '); emit(body, false); i = end; continue;
    }
    let end = -1;
    if (c === '"' || c === "'" || c === '`') {
      end = i + 1;
      while (end < src.length && src[end] !== c && src[end] !== '\n') end += src[end] === '\\' ? 2 : 1;
      end = Math.min(end + 1, src.length);
    } else if (c === '[') {
      const lb = longEnd(i);
      if (lb) { end = src.indexOf(lb.close, i + lb.open); end = end < 0 ? src.length : end + lb.close.length; }
    }
    if (end < 0) end = i + 1;
    const chunk = src.slice(i, end);
    out += chunk; emit(chunk, true); i = end;
  }
  return { code: out, codeLines: code.size };
}

// ---------- 1. lint / parse ----------
function findTool(name, author) {
  const exe = process.platform === 'win32' ? name + '.exe' : name;
  const cands = [name];
  for (const store of ['.aftman', '.rokit', '.foreman']) {
    const dir = path.join(os.homedir(), store, 'tool-storage', author, name);
    if (!fs.existsSync(dir)) continue;
    const vers = fs.readdirSync(dir).sort((a, b) => a.localeCompare(b, undefined, { numeric: true })).reverse();
    for (const v of vers) cands.push(path.join(dir, v, exe));
  }
  for (const c of cands) {
    const r = spawnSync(c, ['--version'], { encoding: 'utf8' });
    if (r.status === 0) return { bin: c, version: r.stdout.trim() };
  }
  return null;
}

function lintSelene(tool) {
  const r = spawnSync(tool.bin, ['--display-style', 'json2', 'src'], { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 << 20 });
  const diags = [];
  let summary = null;
  for (const l of (r.stdout || '').split('\n')) {
    if (!l.trim().startsWith('{')) continue;
    const d = JSON.parse(l);
    if (d.type === 'Summary') summary = d; else if (d.type === 'Diagnostic') diags.push(d);
  }
  if (!summary) return results.push({ name: `lint (${tool.version})`, ok: false, detail: 'selene produced no summary: ' + (r.stderr || '').trim().slice(0, 200) });
  const at = (d) => `${d.primary_label.filename.split('\\').join('/').replace(/^src\//, '')}:${d.primary_label.span.start_line + 1}`;
  const tag = (d) => `${at(d)}  ${d.severity.toLowerCase()}[${d.code}] ${d.message}`;
  const own = diags.filter(d => !isVendored(at(d)));
  const parse = diags.filter(d => d.code === 'parse_error');
  const errs = own.filter(d => d.severity === 'Error' && d.code !== 'parse_error');
  const warns = own.filter(d => d.severity === 'Warning');
  for (const d of [...parse, ...errs]) fail('lint   ' + tag(d));
  if (verbose) for (const d of warns) problems.push('warn   ' + tag(d));
  const vend = diags.length - own.length;
  results.push({ name: `lint (${tool.version})`, ok: parse.length + errs.length === 0,
    detail: `${files.length} files, ${parse.length} parse errors, ${errs.length} errors / ${warns.length} warnings in game code` +
      ` (${vend} vendored diagnostics ignored${verbose ? '' : '; --verbose lists warnings'})` });
}

function lintStylua(tool) {
  // Parse-only fallback: StyLua must parse a file to format it, so its "error parsing" lines are syntax errors.
  const r = spawnSync(tool.bin, ['--syntax', 'luau', '--check', 'src'], { cwd: ROOT, encoding: 'utf8', maxBuffer: 256 << 20 });
  const errs = (r.stderr || '').split(/\r?\n(?=error:)/).filter(e => e.startsWith('error:'));
  for (const e of errs) fail('parse  ' + e.replace(/\s+/g, ' ').trim());
  results.push({ name: `parse (${tool.version}, no lint)`, ok: errs.length === 0, detail: `${files.length} files, ${errs.length} parse errors (selene not runnable)` });
}

const selene = forcedParser === 'stylua' ? null : findTool('selene', 'Kampfkarren');
const stylua = selene ? null : findTool('stylua', 'JohnnyMorganz') || findTool('StyLua', 'JohnnyMorganz');
if (selene) lintSelene(selene);
else if (stylua) lintStylua(stylua);
else results.push({ name: 'lint', ok: false, detail: 'no Luau parser found (selene / StyLua via PATH, aftman or rokit)' });

// ---------- 3a. require paths ----------
// Instance tree = src/ on disk: Foo.luau / Foo.server.luau / Foo.client.luau -> Foo, Foo/init.luau -> module Foo.
const instName = (n) => n.replace(/(\.server|\.client)?\.luau$/, '');
const scriptNode = (abs) => /^init(\.server|\.client)?\.luau$/.test(path.basename(abs)) ? path.dirname(abs) : abs;
function child(node, name) {
  if (!fs.existsSync(node) || !fs.statSync(node).isDirectory()) return { miss: true };
  const kids = fs.readdirSync(node).filter(n => !/^init(\.server|\.client)?\.luau$/.test(n) && (n.endsWith('.luau') || fs.statSync(path.join(node, n)).isDirectory()));
  const hit = kids.find(n => instName(n) === name);
  if (hit) return { node: path.join(node, hit) };
  const near = kids.find(n => instName(n).toLowerCase() === name.toLowerCase());
  return { miss: true, near: near && instName(near) };
}
const isModule = (node) => fs.statSync(node).isDirectory()
  ? fs.existsSync(path.join(node, 'init.luau')) : !/\.(server|client)\.luau$/.test(node);
// Flattens `A:WaitForChild("B")`, `A:FindFirstChild("B")`, `A["B"]`, `game:GetService("B")`, `:Clone()` to `A.B`.
const normalize = (e) => e.replace(/\s+/g, '').replace(/:(?:WaitForChild|FindFirstChild|GetService)\("([^"]+)"(?:,[^)]*)?\)/g, '.$1')
  .replace(/\["([^"]+)"\]/g, '.$1').replace(/:Clone\(\)/g, '');
const PATH_RE = /^[A-Za-z_]\w*(\.[A-Za-z_]\w*)*$/;
const services = new Set(fs.readdirSync(SRC));
function balanced(code, open) { // text inside the parens starting at code[open] === '('
  let depth = 0;
  for (let i = open; i < code.length; i++) {
    if (code[i] === '(') depth++;
    else if (code[i] === ')' && --depth === 0) return code.slice(open + 1, i);
  }
  return null;
}
let reqOk = 0, reqRuntime = 0, reqDynamic = 0, reqOptional = 0;
const reqFails = [];
for (const f of game) {
  const aliases = {};
  const optional = {}; // aliases found with FindFirstChild: an optional system's module, absent in some games
  for (const m of f.code.matchAll(/\blocal\s+([A-Za-z_]\w*)\s*=\s*([^\n]+)/g)) {
    const e = normalize(m[2]);
    if (!PATH_RE.test(e)) continue;
    aliases[m[1]] = m[1] in aliases && aliases[m[1]] !== e ? null : e; // null = ambiguous (redefined differently)
    optional[m[1]] = /:FindFirstChild\(/.test(m[2]);
  }
  const resolve = (expr, depth = 0) => { // -> { node, segs } | null
    const [root, ...rest] = expr.split('.');
    if (root === 'script') return { node: scriptNode(f.abs), segs: rest };
    if (root === 'game') return rest.length && services.has(rest[0]) ? { node: path.join(SRC, rest[0]), segs: rest.slice(1), top: true } : null;
    if (services.has(root) && aliases[root] !== null) return { node: path.join(SRC, root), segs: rest, top: true };
    if (aliases[root] && depth < 8) { const r = resolve(aliases[root], depth + 1); return r && { ...r, segs: [...r.segs, ...rest], opt: r.opt || optional[root] }; }
    return null;
  };
  for (const m of f.code.matchAll(/\brequire\s*\(/g)) {
    const arg = balanced(f.code, m.index + m[0].length - 1);
    const expr = arg && normalize(arg);
    const start = expr && PATH_RE.test(expr) ? resolve(expr) : null;
    if (!start) { reqDynamic++; if (verbose) problems.push(`dyn    ${f.rel}  require(${(arg || '').trim()})`); continue; }
    let node = start.node, depth = start.top ? 0 : 2, err = null; // script-relative paths are always src-owned
    for (const seg of start.segs) {
      if (seg === 'Parent') { node = path.dirname(node); continue; }
      const c = child(node, seg);
      if (c.miss) { err = c.near ? `"${seg}" (on disk: "${c.near}")` : `"${seg}"`; break; }
      node = c.node; depth++;
    }
    const line = f.code.slice(0, m.index).split('\n').length;
    if (err && (start.opt || /:FindFirstChild\(/.test(arg))) { // FindFirstChild = may be absent: an optional system not installed
      reqOptional++; if (verbose) problems.push(`opt    ${f.rel}:${line}  require(${arg.trim()}) optional, not installed`); continue;
    }
    if (err && depth < 1) { reqRuntime++; if (verbose) problems.push(`skip   ${f.rel}:${line}  require(${arg.trim()}) not in src (runtime)`); continue; } // direct child of a service not in src (UiPack, CmdrClient, Assets...)
    if (err) reqFails.push(`require ${f.rel}:${line}  ${arg.trim()}  -> missing ${err}`);
    else if (!isModule(node)) reqFails.push(`require ${f.rel}:${line}  ${arg.trim()}  -> not a ModuleScript (${rel(node)})`);
    else reqOk++;
  }
}
reqFails.forEach(fail);
results.push({ name: 'require paths', ok: reqFails.length === 0,
  detail: `${reqOk} resolved, ${reqFails.length} broken, ${reqRuntime} runtime-only (not in src), ${reqOptional} optional (not installed), ${reqDynamic} dynamic (not checked)` });

// ---------- 3b. bridges ----------
const strings = (s) => [...s.matchAll(/"([^"\n]*)"|'([^'\n]*)'/g)].map(m => m[1] ?? m[2]);
const declared = new Map(); // name -> config
const dupes = [];
for (const f of files.filter(f => f.rel.startsWith(CONFIG_DIR + '/'))) {
  const sub = f.rel.slice(CONFIG_DIR.length + 1);
  if (!/^[^/]+\.luau$|^[^/]+\/init\.luau$/.test(sub)) continue; // Net only reads Config's direct children
  const cfg = sub.split('/')[0].replace(/\.luau$/, '');
  for (const m of f.code.matchAll(/\bBridges\s*=\s*\{/g)) {
    let depth = 0, i = m.index + m[0].length - 1;
    for (; i < f.code.length; i++) { if (f.code[i] === '{') depth++; else if (f.code[i] === '}' && --depth === 0) break; }
    for (const name of strings(f.code.slice(m.index, i))) {
      if (declared.has(name)) dupes.push(`bridge "${name}" declared by both ${declared.get(name)} and ${cfg} (Net asserts)`);
      else declared.set(name, cfg);
    }
  }
}
const used = new Map(); // name -> first use site
let dynamicUses = 0, uses = 0;
for (const f of game.filter(f => !f.rel.endsWith('Shared/Modules/Net.luau'))) {
  const site = (idx) => `${f.rel}:${f.code.slice(0, idx).split('\n').length}`;
  for (const m of f.code.matchAll(/\bNet\.Get\s*\(/g)) {
    uses++;
    const names = strings(balanced(f.code, m.index + m[0].length - 1) || '');
    if (!names.length) dynamicUses++;
    for (const n of names) if (!used.has(n)) used.set(n, site(m.index));
  }
  // Bridge names stored as data for a dynamic Net.Get(kind.Bridge): `Bridge = "PlaceEgg"`.
  for (const m of f.code.matchAll(/\bBridge\s*=\s*"([^"]+)"/g)) if (!used.has(m[1])) used.set(m[1], site(m.index));
}
const undeclared = [...used].filter(([n]) => !declared.has(n));
for (const [n, at] of undeclared) fail(`bridge "${n}" used at ${at} but in no Config Bridges list`);
dupes.forEach(fail);
const unused = [...declared.keys()].filter(n => !used.has(n));
if (unused.length) problems.push(`note   declared but never Net.Get'd: ${unused.join(', ')}`);
results.push({ name: 'bridges declared', ok: undeclared.length + dupes.length === 0,
  detail: `${declared.size} declared, ${used.size} used (${uses} Net.Get, ${dynamicUses} dynamic), ${undeclared.length} undeclared, ${dupes.length} duplicate, ${unused.length} unused` });

// ---------- 4. taste lint (tools/taste_rules.js) ----------
// Preston's rules a static check can catch. A FAIL fails the run; WARN / INFO are listed only.
// `-- taste-ok: <rule id> <reason>` on the hit's line or the line above marks a deliberate exception.
{
  const lineOf = (f, idx) => f.code.slice(0, idx).split('\n').length;
  const at = (f, idx) => `${f.rel}:${lineOf(f, idx)}`;
  const skipString = (code, i) => { const q = code[i]; i++; while (i < code.length && code[i] !== q && code[i] !== '\n') i += code[i] === '\\' ? 2 : 1; return i; };
  // Top-level pieces between the bracket at code[open] and its partner, split on , and ; (strings and nesting respected).
  const split = (code, open) => {
    const out = []; let depth = 0, start = open + 1;
    for (let i = open; i < code.length; i++) {
      const c = code[i];
      if (c === '"' || c === "'" || c === '`') { i = skipString(code, i); continue; }
      if ('({['.includes(c)) depth++;
      else if (')}]'.includes(c)) { if (--depth === 0) { const last = code.slice(start, i); if (last.trim() || out.length) out.push(last); return out; } }
      else if ((c === ',' || c === ';') && depth === 1) { out.push(code.slice(start, i)); start = i + 1; }
    }
    return out;
  };
  const inside = (code, open) => { // text between the bracket at code[open] and its partner
    let depth = 0;
    for (let i = open; i < code.length; i++) {
      const c = code[i];
      if (c === '"' || c === "'" || c === '`') { i = skipString(code, i); continue; }
      if ('({['.includes(c)) depth++;
      else if (')}]'.includes(c) && --depth === 0) return code.slice(open + 1, i);
    }
    return null;
  };
  const args = (code, open) => split(code, open).map(a => a.trim());
  const literal = (a) => { // the value of a lone string / number / boolean literal, else undefined
    const t = (a || '').trim(), m = /^(["'])((?:\\.|(?!\1)[^\\\n])*)\1$/.exec(t);
    if (m) return m[2];
    if (/^-?\d+(\.\d+)?$/.test(t)) return Number(t);
    if (t === 'true' || t === 'false') return t === 'true';
  };
  const fields = (body) => { // a table literal `{ Key = v, ["K"] = v }` -> { Key: 'v source' }
    const out = {}, t = (body || '').trim();
    if (!t.startsWith('{')) return out;
    for (const e of split(t, 0)) {
      const m = /^\s*(?:([A-Za-z_]\w*)|\[\s*["']([^"']+)["']\s*\])\s*=(?!=)([\s\S]*)$/.exec(e);
      if (m) out[m[1] || m[2]] = m[3].trim();
    }
    return out;
  };
  const keys = (body) => Object.keys(fields(body));
  const configCache = {};
  const configTable = (name) => { // the table a Config module returns, as { Field: 'source' } (+ .file)
    if (name in configCache) return configCache[name];
    const f = game.find(g => g.rel === `${CONFIG_DIR}/${name}.luau` || g.rel === `${CONFIG_DIR}/${name}/init.luau`);
    let t = null;
    const ret = f && [...f.code.matchAll(/^return\s*(?:(\{)|([A-Za-z_]\w*))/gm)].pop();
    if (ret && ret[1]) { const o = ret.index + ret[0].length - 1; t = fields('{' + inside(f.code, o) + '}'); }
    else if (ret) {
      const n = ret[2], def = new RegExp(`\\blocal\\s+${n}\\s*=\\s*\\{`).exec(f.code);
      t = def ? fields('{' + inside(f.code, def.index + def[0].length - 1) + '}') : {};
      for (const m of f.code.matchAll(new RegExp(`^${n}\\.([A-Za-z_]\\w*)\\s*=(?!=)\\s*`, 'gm'))) {
        const o = m.index + m[0].length;
        t[m[1]] = f.code[o] === '{' ? '{' + inside(f.code, o) + '}' : f.code.slice(o).split('\n')[0];
      }
    }
    if (t) { // a field that names a local table (`Funnels = Funnels`) reads that table; one the file mutates is .dynamic
      const dynamic = new Set();
      for (const [k, v] of Object.entries(t)) {
        if (!/^[A-Za-z_]\w*$/.test(v) || /^(true|false|nil)$/.test(v)) continue;
        const def = new RegExp(`\\blocal\\s+${v}\\s*=\\s*\\{`).exec(f.code);
        if (!def) continue;
        t[k] = '{' + inside(f.code, def.index + def[0].length - 1) + '}';
        if (new RegExp(`(^|[^.\\w])${v}\\s*\\[[^\\n]*\\]\\s*=(?!=)|table\\.insert\\(\\s*${v}\\s*,`, 'm').test(f.code)) dynamic.add(k);
      }
      Object.defineProperty(t, 'file', { value: f });
      Object.defineProperty(t, 'dynamic', { value: dynamic });
    }
    return (configCache[name] = t);
  };
  // A text argument's value: a string literal, or a dotted path into a required Config module (U.ComingSoon).
  const resolveText = (f, expr) => {
    const lit = literal(expr);
    if (typeof lit === 'string') return lit;
    const m = /^([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*)+)$/.exec((expr || '').trim());
    if (!m) return null;
    let root = m[1], segs = m[2].slice(1).split('.');
    for (let hop = 0; hop < 4; hop++) { // local U = Config.Ui -> follow the alias
      const a = new RegExp(`\\blocal\\s+${root}\\s*=\\s*([A-Za-z_][\\w.]*)\\s*(?:\\n|$)`).exec(f.code);
      if (!a) break;
      const p = a[1].split('.'); root = p[0]; segs = [...p.slice(1), ...segs];
    }
    const req = new RegExp(`\\blocal\\s+${root}\\s*=\\s*require\\(([^)]*)\\)`).exec(f.code);
    const mod = req && /([A-Za-z_]\w*Config)\s*$/.exec(req[1].trim());
    let v = mod && configTable(mod[1]);
    for (const s of segs) {
      if (!v || typeof v !== 'object' || v[s] == null) return null;
      const l = literal(v[s]);
      v = typeof l === 'string' ? l : fields(v[s]);
    }
    return typeof v === 'string' ? v : null;
  };
  const ctxBase = { balanced: inside, strings, args, literal, fields, keys, configTable, resolveText, at };
  const okLines = (f) => f.okLines || (f.okLines = f.text.split('\n').map(l => { const m = /--\s*taste-ok:\s*([\w-]+)\s+\S/.exec(l); return m && m[1]; }));
  const excused = (f, line, id) => { const L = okLines(f); return L[line - 1] === id || L[line - 2] === id; };
  let rules = [];
  try { rules = require('./taste_rules.js'); } catch (e) { fail(`taste  tools/taste_rules.js failed to load: ${e.message}`); results.push({ name: 'taste rules', ok: false, detail: e.message }); }
  const lines = [];
  for (const r of rules) {
    const scope = game.filter(f => (!r.files || r.files(f)) && !(r.allow || []).some(re => re.test(f.rel)));
    const ctx = { ...ctxBase, files: scope };
    let hits = [];
    try {
      if (r.all) hits = r.all(ctx);
      else for (const f of scope) for (const m of f.code.matchAll(r.match)) {
        const msg = r.test ? r.test(m, f, ctx) : r.msg;
        if (msg) hits.push({ f, index: m.index, msg });
      }
    } catch (e) { fail(`taste  rule ${r.id} threw: ${e.stack.split('\n').slice(0, 2).join(' ')}`); results.push({ name: `taste ${r.id}`, ok: false, detail: 'rule threw' }); continue; }
    let excusedN = 0;
    const kept = hits.filter(h => {
      h.line = h.line || lineOf(h.f, h.index);
      if (r.severity !== 'INFO' && excused(h.f, h.line, r.id)) { excusedN++; return false; }
      return true;
    });
    if (r.severity !== 'INFO') for (const h of kept) lines.push(`taste  ${r.severity} [${r.id}] ${h.f.rel}:${h.line}  ${h.msg}`);
    const state = r.severity === 'INFO' ? 'INFO' : kept.length ? r.severity : 'PASS';
    const detail = r.severity === 'INFO' ? (kept.map(h => h.msg).join('; ') || 'n/a')
      : `${kept.length} hit(s)${excusedN ? `, ${excusedN} taste-ok` : ''} - ${r.why}`;
    results.push({ name: `taste ${r.id}`, ok: state !== 'FAIL', state, detail });
  }
  lines.forEach(l => problems.push(l));
}

// ---------- summary ----------
for (const p of problems) console.log(p);
if (problems.length) console.log('');
const w = Math.max(...results.map(r => r.name.length));
console.log(`${'check'.padEnd(w)}  result  detail`);
for (const r of results) console.log(`${r.name.padEnd(w)}  ${(r.state || (r.ok ? 'PASS' : 'FAIL')).padEnd(6)}  ${r.detail}`);
const failed = results.filter(r => !r.ok).length;
console.log(failed ? `\n${failed} check(s) failed` : '\nall checks passed');
process.exit(failed ? 1 : 0);
