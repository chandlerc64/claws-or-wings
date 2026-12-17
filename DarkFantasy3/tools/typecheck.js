#!/usr/bin/env node
// typecheck.js - luau-lsp type check of src/ (no Rojo needed).
// Builds a Rojo-format sourcemap.json from the src/ layout push.js uses (top folder = service, Foo/init.luau =
// ModuleScript Foo with children, .server.luau = Script, .client.luau = LocalScript), then runs
// `luau-lsp analyze` with the Roblox definitions on the game's own files (vendored packages skipped).
// Needs (once per PC): `aftman add --global JohnnyMorganz/luau-lsp@1.70.1` and the definitions file in
// ROBLOXKIT_HOME/luau/globalTypes.d.luau (curl from JohnnyMorganz/luau-lsp scripts/globalTypes.d.luau).
// Usage: node tools/typecheck.js [path filter...]   exit 1 when any error is reported.
const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawnSync } = require('child_process');

const root = path.resolve(__dirname, '..');
const src = path.join(root, 'src');
const home = process.env.ROBLOXKIT_HOME || path.join(os.homedir(), '.robloxkit');
const defs = path.join(home, 'luau', 'globalTypes.d.luau');
const exe = path.join(os.homedir(), '.aftman', 'bin', process.platform === 'win32' ? 'luau-lsp.exe' : 'luau-lsp');
const SKIP = [/[\\/]Packages[\\/]/, /[\\/]ServerPackages[\\/]/, /[\\/]Cmdr/];

function scriptClass(file) {
  if (file.endsWith('.server.luau')) return 'Script';
  if (file.endsWith('.client.luau')) return 'LocalScript';
  return 'ModuleScript';
}
function scriptName(file) {
  return path.basename(file).replace(/\.(server|client)?\.?luau$/, '').replace(/\.$/, '');
}

function node(dir, name, className) {
  const out = { name, className, children: [] };
  const init = path.join(dir, 'init.luau');
  if (fs.existsSync(init)) {
    out.className = 'ModuleScript';
    out.filePaths = [path.relative(root, init)];
  }
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.children.push(node(full, entry.name, 'Folder'));
    } else if (entry.name.endsWith('.luau') && entry.name !== 'init.luau') {
      out.children.push({ name: scriptName(entry.name), className: scriptClass(entry.name), filePaths: [path.relative(root, full)] });
    }
  }
  return out;
}

const SERVICES = { StarterPlayer: 'StarterPlayer' };
const dataModel = { name: 'Game', className: 'DataModel', children: [] };
for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
  if (!entry.isDirectory()) continue;
  const service = node(path.join(src, entry.name), entry.name, SERVICES[entry.name] || entry.name);
  if (entry.name === 'StarterPlayer') {
    for (const child of service.children) child.className = child.name; // StarterPlayerScripts / StarterCharacterScripts
  }
  dataModel.children.push(service);
}
const sourcemap = path.join(root, 'sourcemap.json');
fs.writeFileSync(sourcemap, JSON.stringify(dataModel));

if (!fs.existsSync(exe) || !fs.existsSync(defs)) {
  console.error(`missing ${!fs.existsSync(exe) ? exe : defs} - see the header of tools/typecheck.js`);
  process.exit(2);
}
const filters = process.argv.slice(2);
const files = [];
(function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else if (entry.name.endsWith('.luau') && !SKIP.some((r) => r.test(full)) && (!filters.length || filters.some((f) => full.includes(f)))) files.push(full);
  }
})(src);

const run = spawnSync(exe, ['analyze', `--definitions=@roblox=${defs}`, `--sourcemap=${sourcemap}`, '--platform=roblox', '--no-strict-dm-types', ...files], { encoding: 'utf8', cwd: root });
const lines = `${run.stdout}${run.stderr}`.split(/\r?\n/).filter(Boolean);
const rel = new Set(files.map((f) => path.relative(root, f)));
// only report the files asked for (requires pull in packages / dynamic GUI kit modules that type-check noisily)
const errors = lines.filter((l) => /\((\d+),(\d+)\)/.test(l) && rel.has(path.relative(root, l.split(/[ (]/)[0])));
for (const l of errors) console.log(path.relative(root, l));
console.log(`\n${files.length} files, ${errors.length} problem(s)`);
process.exit(errors.length ? 1 : 0);
