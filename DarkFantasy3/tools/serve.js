// Static server for tools/ on 127.0.0.1:<servePort> (push.lua, install.lua, diff.lua, textures...).
// The URL is /push.lua, not /tools/push.lua.
const fs = require('fs'), path = require('path'), { serve } = require('./ports');
require('http').createServer((q, r) => {
  const file = path.join(__dirname, decodeURIComponent(q.url.split('?')[0]));
  if (!file.startsWith(__dirname + path.sep)) { r.statusCode = 403; return r.end(); }
  try { r.end(fs.readFileSync(file)); } catch (e) { r.statusCode = 404; r.end(); }
}).listen(serve, '127.0.0.1', () => console.log('serve.js: tools/ on http://127.0.0.1:' + serve));
