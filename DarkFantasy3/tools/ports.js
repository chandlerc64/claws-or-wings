// Ports + place for this game's helper servers: tools/kit.json, overridable with KIT_SERVE_PORT /
// KIT_SYNC_PORT so two games (or two checkouts) never fight over one port.
const kit = require('./kit.json');
module.exports = {
  name: kit.name,
  placeId: kit.placeId,
  serve: Number(process.env.KIT_SERVE_PORT || kit.servePort),
  sync: Number(process.env.KIT_SYNC_PORT || kit.syncPort),
};
