// Uploads PNGs as Image assets (and .ogg / .mp3 as Audio assets: counts against the monthly audio upload quota) through Open Cloud (ROBLOX_API_KEY) and prints { file: assetId }.
// Creator = the owner of the place the textures are for: set UPLOAD_GROUP=<groupId> or UPLOAD_USER=<userId>
// (check game.CreatorType / game.CreatorId in Studio first; a texture owned by the wrong creator may not load).
// Ids are cached next to the files in uploads.json (keyed by file name + size + mtime), so a re-run only uploads what changed.
//   node tools/upload_images.js <folder> <name filter>
const fs = require('fs');
const path = require('path');

const CREATOR = process.env.UPLOAD_GROUP ? { groupId: process.env.UPLOAD_GROUP } : { userId: process.env.UPLOAD_USER };
if (!CREATOR.groupId && !CREATOR.userId) { console.error('set UPLOAD_GROUP or UPLOAD_USER'); process.exit(1); }
const [dir, filter] = process.argv.slice(2);
const cachePath = path.join(dir, 'uploads.json');
const cache = fs.existsSync(cachePath) ? JSON.parse(fs.readFileSync(cachePath, 'utf8')) : {};
const headers = { 'x-api-key': process.env.ROBLOX_API_KEY };
const AUDIO = /\.(ogg|mp3)$/;
const sleep = ms => new Promise(r => setTimeout(r, ms));

// Windows now and then refuses the write (indexer / scanner holding the file): retry before giving up
async function save() {
  for (let i = 0; ; i++) {
    try {
      fs.writeFileSync(cachePath, JSON.stringify(cache, null, 1));
      return;
    } catch (e) {
      if (i >= 8) throw e;
      await sleep(700);
    }
  }
}

async function upload(file) {
  const form = new FormData();
  form.append('request', JSON.stringify({
    assetType: AUDIO.test(file) ? 'Audio' : 'Image',
    displayName: path.basename(file).replace(/\.\w+$/, '').slice(0, 50),
    description: 'Kit texture upload',
    creationContext: { creator: CREATOR },
  }));
  form.append('fileContent', new Blob([fs.readFileSync(file)], { type: AUDIO.test(file) ? (file.endsWith('.mp3') ? 'audio/mpeg' : 'audio/ogg') : 'image/png' }), path.basename(file));
  const res = await fetch('https://apis.roblox.com/assets/v1/assets', { method: 'POST', headers, body: form });
  const body = await res.json();
  if (!res.ok) throw new Error(`${path.basename(file)}: ${res.status} ${JSON.stringify(body)}`);
  for (let i = 0; i < 40; i++) {
    await sleep(1500);
    const op = await (await fetch(`https://apis.roblox.com/assets/v1/${body.path}`, { headers })).json();
    if (op.done) {
      if (!op.response) throw new Error(`${path.basename(file)}: ${JSON.stringify(op)}`);
      return op.response.assetId;
    }
  }
  throw new Error(`${path.basename(file)}: operation never finished`);
}

(async () => {
  const out = {};
  for (const name of fs.readdirSync(dir).filter(f => /\.(png|ogg|mp3)$/.test(f) && (!filter || f.includes(filter)))) {
    const file = path.join(dir, name);
    const stat = fs.statSync(file);
    const key = `${name}:${stat.size}:${Math.round(stat.mtimeMs)}`;
    if (!cache[key]) {
      cache[key] = await upload(file);
      await save();
    }
    out[name] = cache[key];
  }
  console.log(JSON.stringify(out));
})().catch(e => { console.error(String(e)); process.exit(1); });
