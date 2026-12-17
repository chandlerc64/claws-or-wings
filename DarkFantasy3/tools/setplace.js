// tools/setplace.js - point a kit game at its Studio place: `node tools/setplace.js <placeId>`.
// Writes the id into tools/kit.json, the PlaceId guards in tools/PUSH.md and the PlaceId line in CLAUDE.md
// (new.js fills them at scaffold time from --place; run this once the place exists if you scaffolded first).
// Find the id: Studio Home > Game Settings, or `print(game.PlaceId)` in the command bar of the open place.
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const id = Number(process.argv[2]);
if (!Number.isInteger(id) || id <= 0) {
  console.error('usage: node tools/setplace.js <placeId>');
  process.exit(1);
}
const kitFile = path.join(ROOT, 'tools', 'kit.json');
const kit = JSON.parse(fs.readFileSync(kitFile, 'utf8'));
kit.placeId = id;
fs.writeFileSync(kitFile, JSON.stringify(kit, null, 2) + '\n');
const edits = [
  ['tools/PUSH.md', /game\.PlaceId ~= \d+/g, `game.PlaceId ~= ${id}`],
  ['tools/PUSH.md', /`placeId` \d+/g, `\`placeId\` ${id}`],
  ['CLAUDE.md', /PlaceId: \d+[^.\n]*/g, `PlaceId: ${id}`],
];
for (const [file, pattern, text] of edits) {
  const p = path.join(ROOT, file);
  if (fs.existsSync(p)) fs.writeFileSync(p, fs.readFileSync(p, 'utf8').replace(pattern, text));
}
console.log(`placeId ${id} -> tools/kit.json, tools/PUSH.md guards, CLAUDE.md`);
