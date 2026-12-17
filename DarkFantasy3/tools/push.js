// Builds tools/push.lua: creates or updates every script under ../src at its Studio path
// (the game's src already holds the vendored packages and kit systems, so one push installs all).
// `node tools/push.js Name1 Folder/Name2` limits it to scripts with those names (or path endings).
// UI pack: when ../assets/ui/GameUI.json exists and ReplicatedStorage has no UiPack yet, the push also
// runs tools/ui_import.lua to build it (needs serve.js AND sync.js running). Re-import after a pack edit
// with the ui_import snippet (tools/ui_import.lua header) - push never replaces an existing UiPack.
const fs = require('fs'), path = require('path'), { collect, render } = require('./bundle'), ports = require('./ports');
const PACK = 'ui/GameUI.json', PACK_NAME = 'UiPack'; // = UiPackConfig.Root
const only = process.argv.slice(2);
let entries = collect(path.join(__dirname, '..', 'src'));
if (only.length) {
  entries = entries.filter(e => !e.dir && only.some(o => o === e.name || ('/' + [...e.segs, e.name].join('/')).endsWith('/' + o)));
}
const hasPack = fs.existsSync(path.join(__dirname, '..', 'assets', PACK));
const tail = !hasPack ? '' :
  `if not game:GetService("ReplicatedStorage"):FindFirstChild("${PACK_NAME}") then\n` +
  `\tlocal Http = game:GetService("HttpService")\n` +
  `\tlocal import = loadstring(Http:GetAsync("http://127.0.0.1:${ports.serve}/ui_import.lua?" .. tick()))()\n` +
  `\ttable.insert(log, import({ Port = ${ports.sync}, In = "${PACK}", Parent = game:GetService("ReplicatedStorage"), Name = "${PACK_NAME}" }))\n` +
  `end\n`;
fs.writeFileSync(path.join(__dirname, 'push.lua'), render(entries, tail));
console.log(entries.filter(e => !e.dir).length + ' scripts -> tools/push.lua' + (hasPack ? ' (+ UiPack import if missing)' : ''));
