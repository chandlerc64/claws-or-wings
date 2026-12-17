// Builds tools/install.lua: installs any Luau tree into a place WITHOUT touching src/ - e.g. a raw
// `wally install` Packages folder (link modules + _Index, default.project.json $path honoured).
//   node tools/install.js <dir> <Service/Folder/...>
//   node tools/install.js C:\scratch\Packages ReplicatedStorage/Packages
// Then load it from Studio exactly like push.lua, with /install.lua (tools/PUSH.md).
const fs = require('fs'), path = require('path'), { collect, render } = require('./bundle');
const [dir, at] = process.argv.slice(2);
if (!dir || !at) throw new Error('usage: node tools/install.js <dir> <Service/Folder/...>');
const prefix = at.split('/').filter(Boolean);
const entries = collect(path.resolve(dir)).map(e => ({ ...e, segs: [...prefix, ...e.segs] }));
fs.writeFileSync(path.join(__dirname, 'install.lua'), render(entries));
console.log(entries.filter(e => !e.dir).length + ' scripts -> tools/install.lua (under ' + prefix.join('.') + ')');
