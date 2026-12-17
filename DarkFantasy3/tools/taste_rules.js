// tools/taste_rules.js - the taste lint: Preston's rules that a static check can catch, as data. check.js runs them
// after its own checks. ONE entry per rule:
//   id        kebab-case name (what a `-- taste-ok: <id> <reason>` comment names)
//   severity  FAIL (check.js exits 1) | WARN (listed, exit 0) | INFO (an inventory a reviewer reads, never fails)
//   why       one line + where the rule is written (skills/roblox-craft/...)
//   files     optional (f) => bool: which game files the rule reads (default all; vendored packages never)
//   allow     optional [RegExp] on the file path: places the rule's own text names as exceptions
//   match     a RegExp (flag g) run over each file's code (comments stripped, strings kept) ...
//   test      ... optional (m, f, ctx) => message | false for each match (default: msg)
//   msg       the default message for a match
//   all       OR (ctx) => [{ f, index | line, msg }] for rules that compare files (bridges, funnels, configs)
// A deliberate exception: `-- taste-ok: <id> <reason>` on the hit's line or the line above it (a reason is required).
// Add a rule whenever Preston corrects something a static check could catch: see "How to add a rule" in
// skills/roblox-craft/references/tools.md. Only add rules that rarely give false positives.
const client = (f) => /^(StarterPlayer|StarterGui|ReplicatedFirst)\//.test(f.rel);
const server = (f) => /^(ServerScriptService|ServerStorage)\//.test(f.rel);
const configFile = (f) => f.rel.startsWith('ReplicatedStorage/Shared/Config/');

// The bridge names a file binds to local names (`local b = Net.Get("X")`), plus direct `Net.Get("X"):<method>(` sites.
function bridgeSites(f, method) {
  const out = [], alias = {};
  for (const m of f.code.matchAll(/\blocal\s+([A-Za-z_]\w*)\s*=\s*Net\.Get\(\s*"([^"]+)"\s*\)\s*(?:\n|;|$)/g)) alias[m[1]] = m[2];
  const re = new RegExp(`(?:\\bNet\\.Get\\(\\s*"([^"]+)"\\s*\\)|\\b([A-Za-z_]\\w*))\\s*:\\s*${method}\\s*\\(`, 'g');
  for (const m of f.code.matchAll(re)) {
    const name = m[1] || alias[m[2]];
    if (name) out.push({ name, index: m.index, open: m.index + m[0].length - 1 });
  }
  return out;
}

module.exports = [
  {
    id: 'shop-grant-def',
    severity: 'FAIL',
    why: 'a ShopService grant gets item = { Key, Kind, Def, Product }: the product fields (Minutes, Count, Amount...) are on item.Def. Race Your Snail 2026-11-04: item.Minutes was nil, so the live R$49 Luck Potion errored on every purchase (scripting.md "Shop grants")',
    files: server,
    match: /RegisterGrant\s*\(/g,
    test: (m, f, ctx) => {
      const body = ctx.balanced(f.code, m.index + m[0].length - 1) || '';
      const hit = body.match(/\bitem\.(?!Def\b|Key\b|Kind\b|Product\b|Pass\b)([A-Z]\w*)/);
      return hit ? `grant reads item.${hit[1]} - product fields live on item.Def.${hit[1]}` : false;
    },
  },
  {
    id: 'funnel-names',
    severity: 'FAIL',
    why: 'FunnelService drops any name FunnelConfig does not list (references/scripting.md "FunnelService.Event silently drops keys")',
    all(ctx) {
      const cfg = ctx.configTable('FunnelConfig');
      if (!cfg) return [];
      const events = new Set(ctx.keys(cfg.Events)), once = ctx.keys(cfg.Once);
      const funnels = {};
      for (const [name, body] of Object.entries(ctx.fields(cfg.Funnels))) {
        const def = ctx.fields(body);
        funnels[name] = { steps: ctx.strings(def.Steps || ''), client: ctx.strings(def.Client || '') };
      }
      const onboarding = ctx.strings(cfg.Onboarding || '');
      const out = [];
      for (const f of ctx.files) {
        for (const m of f.code.matchAll(/\b(FunnelService|AnalyticsController)\.(Event|Step|Once|Onboard)\s*\(/g)) {
          const a = ctx.args(f.code, m.index + m[0].length - 1).map(ctx.literal);
          const hit = (msg) => out.push({ f, index: m.index, msg });
          const call = `${m[1]}.${m[2]}`;
          if (m[1] === 'AnalyticsController') { // client report: (funnel, step) must be in Funnels[funnel].Client
            if (m[2] !== 'Step' || typeof a[0] !== 'string') continue;
            if (!funnels[a[0]]) { if (!cfg.dynamic.has('Funnels')) hit(`${call}("${a[0]}") - no FunnelConfig.Funnels.${a[0]}`); }
            else if (typeof a[1] === 'string' && !funnels[a[0]].client.includes(a[1])) hit(`${call}("${a[0]}", "${a[1]}") - not in Funnels.${a[0]}.Client (the server ignores it)`);
          } else if (m[2] === 'Event' && typeof a[1] === 'string' && !events.has(a[1]) && !cfg.dynamic.has('Events')) hit(`${call}(player, "${a[1]}") - no FunnelConfig.Events.${a[1]}`);
          else if (m[2] === 'Step' && typeof a[1] === 'string') {
            if (!funnels[a[1]]) { if (!cfg.dynamic.has('Funnels')) hit(`${call}(player, "${a[1]}") - no FunnelConfig.Funnels.${a[1]}`); }
            else if (typeof a[2] === 'string' && !funnels[a[1]].steps.includes(a[2])) hit(`${call}(player, "${a[1]}", "${a[2]}") - not in Funnels.${a[1]}.Steps`);
          } else if (m[2] === 'Once' && typeof a[1] === 'string' && !once.includes(a[1]) && !cfg.dynamic.has('Once')) hit(`${call}(player, "${a[1]}") - no FunnelConfig.Once.${a[1]}`);
          else if (m[2] === 'Onboard' && typeof a[1] === 'string' && !onboarding.includes(a[1])) hit(`${call}(player, "${a[1]}") - not in FunnelConfig.Onboarding`);
        }
      }
      return out;
    },
  },
  {
    id: 'no-riser-loop',
    severity: 'FAIL',
    why: 'Preston (TGD 2026-11-02): the electric riser loop under a throw / roll count-up is "so annoying just wipe it from games from now on" (taste.md "Audio & music")',
    match: /(?:Loop|Play)\s*\(\s*["'][A-Za-z]*Riser["']/g,
    msg: 'a Riser sound loop - Preston bans suspense risers; use ticks + visuals',
  },
  {
    id: 'no-manual-click',
    severity: 'FAIL',
    why: 'every button already clicks once (Ui.OnClick for pack buttons, SoundController\'s button audit for the rest): a manual Click doubles it (references/ui.md "Studio-made buttons", scripting.md "strip the game\'s manual Click plays")',
    allow: [/\/SoundController\.luau$/],
    match: /\.\s*Play\s*\(\s*["']Click["']/g,
    msg: 'Play("Click") - the button already clicks; drop it',
  },
  {
    id: 'confetti-real-money-only',
    severity: 'FAIL',
    why: 'confetti only on real-money buys; free claims get card pops, rays and fly-ins instead (taste.md "Reveals & celebrations", polish.md "Celebrate real money only")',
    allow: [/\/ShopController\.luau$/, /\/UiPack\/Celebrate\.luau$/], // ShopController.Celebrate = the purchase path
    match: /\bCelebrate\.Play\s*\(/g,
    test: (m, f, ctx) => !/\bConfetti\s*=\s*false\b/.test(ctx.balanced(f.code, m.index + m[0].length - 1) || '') &&
      'Celebrate.Play without Confetti = false outside the purchase path (ShopController.Celebrate)',
  },
  {
    id: 'scheduler-frame-loops',
    severity: 'FAIL',
    why: 'client per-frame work binds a Scheduler job, never its own RenderStepped / Heartbeat (systems/Scheduler/README.md, playbooks/core-verb.md); the ReplicatedFirst loading screen is the exception (scripting.md)',
    files: (f) => client(f) || (f.rel.startsWith('ReplicatedStorage/') && !configFile(f)),
    allow: [/^ReplicatedFirst\//, /\/Modules\/Scheduler\.luau$/],
    // Stepped / PreSimulation / PreAnimation are physics-timed: the Scheduler has no tier for them, so they stay allowed.
    match: /\.\s*(RenderStepped|Heartbeat|PreRender|PostSimulation)\s*:\s*Connect\s*\(/g,
    // Shared modules may run on the server, where Heartbeat is fine; RenderStepped / PreRender only exist on a client.
    test: (m, f) => (client(f) || /^(RenderStepped|PreRender)$/.test(m[1])) &&
      `RunService.${m[1]}:Connect - bind Scheduler.Bind(name, tier, fn) instead (BindToRenderStep if it must run after the camera)`,
  },
  {
    id: 'bridge-one-payload',
    severity: 'FAIL',
    why: 'always ONE table payload: server Fire(player, {..}), client Fire({..}) (references/scripting.md "Networking")',
    files: (f) => client(f) || server(f),
    all(ctx) {
      const out = [];
      for (const f of ctx.files) {
        const max = client(f) ? 1 : 2;
        for (const s of bridgeSites(f, 'Fire')) {
          const a = ctx.args(f.code, s.open);
          const last = a.length ? a[a.length - 1].trim() : '';
          if (a.length > max) out.push({ f, index: s.index, msg: `"${s.name}":Fire with ${a.length} arguments - pack them in one table` });
          else if (a.length === max && /^(["'`\d-]|true\b|false\b)/.test(last)) out.push({ f, index: s.index, msg: `"${s.name}":Fire(${last}) - the payload is a table, not a bare value` });
        }
      }
      return out;
    },
  },
  {
    id: 'one-client-connect',
    severity: 'FAIL',
    why: 'one client Connect per bridge; a second may never receive anything - relay through ClientState.Emit (references/scripting.md "One client Connect per bridge")',
    files: client,
    all(ctx) {
      const by = new Map();
      for (const f of ctx.files) for (const s of bridgeSites(f, 'Connect')) {
        if (!by.has(s.name)) by.set(s.name, []);
        by.get(s.name).push({ f, index: s.index });
      }
      const out = [];
      for (const [name, sites] of by) {
        if (sites.length < 2) continue;
        const where = sites.map(s => ctx.at(s.f, s.index)).join(', ');
        for (const s of sites) out.push({ ...s, msg: `bridge "${name}" connected ${sites.length}x on the client (${where})` });
      }
      return out;
    },
  },
  {
    id: 'one-process-receipt',
    severity: 'FAIL',
    why: 'exactly ONE ProcessReceipt in the game; a second assignment silently replaces the first (references/scripting.md "Receipts")',
    files: server,
    all(ctx) {
      const sites = ctx.files.flatMap(f => [...f.code.matchAll(/\bMarketplaceService"?\)?\s*\.\s*ProcessReceipt\s*=(?!=)/g)].map(m => ({ f, index: m.index })));
      if (sites.length < 2) return [];
      const where = sites.map(s => ctx.at(s.f, s.index)).join(', ');
      return sites.map(s => ({ ...s, msg: `ProcessReceipt assigned ${sites.length}x (${where}) - route every product through one handler` }));
    },
  },
  {
    id: 'square-needs-icon',
    severity: 'FAIL',
    why: 'a pack Square/Wide without its own Icon keeps the pack default book art (Slime Army 2026-11-30: "were not doing this slop ui again"); every widget is themed to the game (taste.md Defaults "Kit UI pieces")',
    match: /(?:UiPack|Widgets)\.(?:Square|Wide)\(\{(?![^}]*\bIcon\s*=)/g,
    msg: 'Square/Wide built with no Icon - give it the game own icon/art (or build a themed card instead of the stock piece)',
  },
  {
    id: 'kit-default-music',
    severity: 'FAIL',
    why: 'the kit default playlist played in every game and Preston got tired of it (Slime Army 2026-11-30: "fix the music aswell lol im getting tired of it"); each game picks its own themed set (taste.md Audio & music)',
    match: /rbxassetid:\/\/1840383905|rbxassetid:\/\/9040172578/g,
    msg: 'the kit default Main playlist - pick this game its own themed music (MusicConfig.Moods + SoundService.MusicTracks preview)',
  },
  {
    id: 'blender-not-parts',
    severity: 'FAIL',
    why: 'every visible world asset is a Blender mesh, never Studio Parts built in code (Preston 2026-10-30: "never build stuff with studio parts always in blender"; tastes/preston/taste.md Defaults "World assets")',
    match: /Instance\.new\(\s*"(Part|WedgePart|CornerWedgePart|TrussPart)"\s*\)/g,
    msg: 'a Part built in code - model it in Blender (assets/blender/*.py pack); invisible colliders / effect holders / the pit balls need `-- taste-ok: blender-not-parts <why>`',
  },
  {
    id: 'no-precise-collision',
    severity: 'FAIL',
    why: 'never PreciseConvexDecomposition: Box / Hull / invisible blocks (references/modeling.md "Collision")',
    match: /\bPreciseConvexDecomposition\b/g,
    msg: 'PreciseConvexDecomposition - use Box / Hull or invisible collision blocks',
  },
  {
    id: 'no-runtime-streaming',
    severity: 'FAIL',
    why: 'never write place-level properties at runtime: StreamingEnabled throws "lacking capability Plugin" (references/scripting.md bootstrap rules)',
    allow: [/^ServerStorage\/(Builder|DevTools)\//], // WorldBuilder steps run from Studio, with plugin capability
    match: /\.\s*StreamingEnabled\s*=(?!=)/g,
    msg: 'StreamingEnabled written at runtime - set it in Studio',
  },
  {
    id: 'field-shadows-method',
    severity: 'FAIL',
    why: 'a field named like a method overwrites it: self.Flash = frame kills :Flash() (references/scripting.md "Module conventions")',
    all(ctx) {
      const out = [];
      for (const f of ctx.files) {
        const methods = new Set([...f.code.matchAll(/\bfunction\s+[A-Za-z_]\w*:([A-Za-z_]\w*)\s*\(/g)].map(m => m[1]));
        if (!methods.size) continue;
        for (const m of f.code.matchAll(/\bself\.([A-Za-z_]\w*)\s*=(?!=)/g))
          if (methods.has(m[1])) out.push({ f, index: m.index, msg: `self.${m[1]} = ... overwrites the method :${m[1]}() - rename the field` });
      }
      return out;
    },
  },
  {
    id: 'toast-words',
    severity: 'WARN',
    why: 'toasts are 2-5 punchy words and only what the screen does not show (references/ui.md "Toasts", taste.md "Notifications")',
    all(ctx) {
      const out = [];
      const words = (s) => s.replace(/<[^>]*>/g, ' ').replace(/%[-+ #0-9.]*[a-zA-Z]/g, 'X').split(/\s+/).filter(w => /[\w]/.test(w)).length;
      for (const f of ctx.files) {
        for (const m of f.code.matchAll(/\b(NotifyController\.Toast|NotifyService\.Send)\s*\(/g)) {
          const a = ctx.args(f.code, m.index + m[0].length - 1);
          const textArg = m[1] === 'NotifyService.Send' ? a[1] : a[0];
          const sticky = m[1] === 'NotifyController.Toast' && a[2] && a[2].trim() !== 'false' && a[2].trim() !== 'nil';
          const kind = ctx.literal(m[1] === 'NotifyService.Send' ? a[2] : a[1]);
          if (!textArg || sticky || kind === 'Announcement') continue; // tutorial steps + server announcements run longer
          const text = ctx.resolveText(f, textArg);
          if (text != null && words(text) > 5) out.push({ f, index: m.index, msg: `toast "${text.slice(0, 70)}" is ${words(text)} words (2-5)` });
        }
      }
      return out;
    },
  },
  {
    id: 'neon-not-white',
    severity: 'WARN',
    why: 'Neon\'s on-screen brightness IS its colour: pure white blows out in bloom, keep channels under ~235 (references/vfx.md "Neon, bloom and lights")',
    all(ctx) {
      const out = [];
      const white = /Color3\.fromRGB\(\s*255\s*,\s*255\s*,\s*255\s*\)|Color3\.new\(\s*1\s*,\s*1\s*,\s*1\s*\)/;
      for (const f of ctx.files) {
        const lines = f.code.split('\n');
        lines.forEach((l, i) => {
          if (!/Enum\.Material\.Neon\b/.test(l)) return;
          const near = lines.slice(Math.max(0, i - 2), i + 3).join('\n');
          if (white.test(near)) out.push({ f, line: i + 1, msg: 'Neon next to a pure-white Color - tone it down (no channel above ~235)' });
        });
      }
      return out;
    },
  },
  {
    id: 'no-dof-shadows',
    severity: 'WARN',
    why: 'he cut depth-of-field and global shadows ("meh just drop the blur", "meh just drop global shadows") (taste.md "Lighting & sky")',
    match: /\bDepthOfFieldEffect\b|\bGlobalShadows\s*=\s*true\b/g,
    msg: 'depth-of-field / GlobalShadows = true - rejected taste; add only when asked',
  },
  {
    id: 'billboard-sibling',
    severity: 'WARN',
    why: 'code-made BillboardGui / SurfaceGui default to Global ZIndex and hide pack text behind faces: set ZIndexBehavior = Sibling (references/ui.md "World-space UI")',
    files: (f) => !configFile(f),
    all(ctx) {
      const out = [];
      for (const f of ctx.files) {
        // Only bites with layered pack art inside (a Pill's text behind its face); a lone TextLabel is fine under Global.
        if (/ZIndexBehavior/.test(f.code) || !/\bUiPack\b|\bPack\.|\bWidgets?\b/.test(f.code)) continue;
        for (const m of f.code.matchAll(/\b(?:Instance\.new|\.Make)\s*\(\s*"(BillboardGui|SurfaceGui)"/g))
          out.push({ f, index: m.index, msg: `${m[1]} made in code with no ZIndexBehavior = Sibling in the file` });
      }
      return out;
    },
  },
  {
    id: 'tutorial-steps',
    severity: 'FAIL',
    why: 'TutorialConfig.Gates is a LIST { { Path, From } } with From = a step Id or "Done", and every TutorialService call names a real step (systems/Tutorial README; one-shot run 1 wrote Gates as a map and nothing caught it)',
    all(ctx) {
      const cfg = ctx.configTable('TutorialConfig');
      if (!cfg || !cfg.Steps || cfg.dynamic.has('Steps') || !cfg.Steps.trim().startsWith('{')) return [];
      const f = cfg.file, out = [];
      const where = (src) => Math.max(0, f.code.indexOf(src.trim().slice(0, 60)));
      const ids = new Set();
      for (const step of ctx.args(cfg.Steps, 0).filter(Boolean)) {
        const id = ctx.literal(ctx.fields(step).Id);
        if (typeof id === 'string') ids.add(id);
        else out.push({ f, index: where(step), msg: 'a Steps entry has no string Id' });
      }
      for (const step of ctx.args(cfg.Steps, 0).filter(Boolean)) {
        const resume = ctx.literal(ctx.fields(step).ResumeAt);
        if (typeof resume === 'string' && !ids.has(resume)) out.push({ f, index: where(step), msg: `ResumeAt = "${resume}" is not a step Id` });
      }
      const gates = (cfg.Gates || '{}').trim();
      if (gates.startsWith('{') && !cfg.dynamic.has('Gates')) {
        for (const gate of ctx.args(gates, 0).filter(Boolean)) {
          const key = /^(?:([A-Za-z_]\w*)|\[\s*["']([^"']+)["']\s*\])\s*=(?!=)/.exec(gate);
          if (key) { out.push({ f, index: where(gate), msg: `Gates.${key[1] || key[2]} = ...: Gates is a list { { Path = { ScreenGui, ... }, From = stepId | "Done" } }, not a map` }); continue; }
          const g = ctx.fields(gate), from = ctx.literal(g.From);
          if (!g.Path || !g.Path.trim().startsWith('{')) out.push({ f, index: where(gate), msg: 'a Gates entry has no Path = { ScreenGui, child... } list' });
          if (typeof from !== 'string') out.push({ f, index: where(gate), msg: 'a Gates entry has no string From (a step Id or "Done")' });
          else if (from !== 'Done' && !ids.has(from)) out.push({ f, index: where(gate), msg: `Gates From = "${from}" is not a step Id or "Done"` });
        }
      }
      for (const g of ctx.files) {
        for (const m of g.code.matchAll(/\bTutorialService\.(Advance|Rewind|Restart)\s*\(/g)) {
          const id = ctx.literal(ctx.args(g.code, m.index + m[0].length - 1)[1]);
          if (typeof id === 'string' && !ids.has(id)) out.push({ f: g, index: m.index, msg: `TutorialService.${m[1]}(player, "${id}") - no TutorialConfig step "${id}"` });
        }
      }
      return out;
    },
  },
  {
    id: 'hud-inventory',
    severity: 'INFO',
    why: 'No default HUD: ship only the buttons and stats Preston asked for (taste.md "HUD"); a reviewer checks this list against the brief',
    all(ctx) {
      const cfg = ctx.configTable('HudConfig');
      if (!cfg) return [];
      const names = (body) => [...(body || '').matchAll(/\bName\s*=\s*"([^"]+)"/g)].map(m => m[1]);
      // Button groups: a Buttons = { Left = {..}, .. } table, or (older HudConfigs) top-level Left / Right / Offers.
      const src = cfg.Buttons ? ctx.fields(cfg.Buttons) : cfg;
      const listed = cfg.Buttons ? Object.keys(src) : ['Left', 'Right', 'Offers'];
      const groups = listed.filter(g => src[g] && src[g].trim().startsWith('{')).map(g => `${g}: ${names(src[g]).join(', ') || '-'}`);
      const stats = names(cfg.Stats);
      const cash = cfg.Cash && cfg.Cash.trim() !== 'nil' ? ['Cash'] : [];
      const chips = names(ctx.fields(cfg.Status || '').Chips);
      return [{ f: cfg.file, line: 1, msg: `HUD buttons ${groups.join(' | ') || 'none'}; stats ${[...cash, ...stats].join(', ') || 'none'}; status chips ${chips.join(', ') || 'none'}` }];
    },
  },
];
