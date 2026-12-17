// Two-way bridge between Studio and ../src on 127.0.0.1:<syncPort> (Studio reaches it with HttpService).
//   GET  /list        -> JSON array of every src file path ("ServerScriptService/Game/Main.server.luau")
//   GET  /src/<path>  -> the file on disk (404 if missing)
//   POST /src/<path>  -> writes the request body to that file (creates folders)
//   GET|POST /assets/<path> -> the same for ../assets (UI pack exports: tools/ui_export.lua, ui_import.lua)
// tools/diff.lua uses it to diff Studio's scripts against disk and pull Studio-side edits into src/.
const http = require('http'), fs = require('fs'), path = require('path'), { sync } = require('./ports');
const root = path.join(__dirname, '..', 'src');
const assets = path.join(__dirname, '..', 'assets');
const list = (d, out = []) => {
  for (const f of fs.readdirSync(d)) {
    const p = path.join(d, f);
    fs.statSync(p).isDirectory() ? list(p, out) : out.push(path.relative(root, p).split(path.sep).join('/'));
  }
  return out;
};
http.createServer((q, r) => {
  const url = decodeURIComponent(q.url.split('?')[0]);
  if (url === '/list') return r.end(JSON.stringify(list(root)));
  const base = url.startsWith('/assets/') ? assets : root;
  const file = path.join(base, url.replace(/^\/(src|assets)\//, ''));
  if (!file.startsWith(base + path.sep)) { r.statusCode = 403; return r.end(); }
  if (q.method === 'POST') {
    const chunks = [];
    q.on('data', c => chunks.push(c));
    q.on('end', () => {
      fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, Buffer.concat(chunks));
      r.end('ok');
    });
    return;
  }
  try { r.end(fs.readFileSync(file)); } catch (e) { r.statusCode = 404; r.end(); }
}).listen(sync, '127.0.0.1', () => console.log('sync.js: src/ on http://127.0.0.1:' + sync));
