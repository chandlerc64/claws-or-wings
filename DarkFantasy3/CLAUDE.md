# DarkFantasy3

Roblox game scaffolded from RobloxKit (the roblox-craft plugin; `KIT.json` records the kit path, commit
and systems used). Load the **roblox-craft** skill before any work here - it is the workflow and the
quality bar (UI, scripting, VFX, Blender, Studio MCP).

Taste: preston
(Read `skills/roblox-craft/tastes/<taste>/taste.md` + `working.md` in the kit before building or polishing: the
user's own look-and-feel defaults. Add new approvals / rejections to it at session end.)

## Source of truth

- Code lives on disk in `src/` and is pushed into Studio - never edit scripts only in Studio.
  `src/<Service>/<Folder>/.../Name[.server|.client].luau`; `Foo/init.luau` = ModuleScript Foo with children.
- `src/` already contains the vendored packages (BridgeNet2, ProfileStore, Cmdr) and the kit systems.
- Before every push: `node tools/check.js` (lint, require paths, bridges) must pass.
- Push loop, diff snippet and PlaceId guard: `tools/PUSH.md`. Ports: `tools/kit.json`
  (serve 34990, sync 34991). PlaceId: 81079930569057 (0 = not set: `node tools/setplace.js <placeId>`).
- UI: every screen is built from the GameUI pack (`ReplicatedStorage.UiPack`, installed by the first push;
  `docs/UI_PACK.md`). Cmdr admin = `CmdrConfig.Admins` (your Roblox UserId).
- Diff before every push on a shared place; push never deletes (remove scripts in Studio AND on disk).

## Conventions (the kit house rules)

- Every system = `Services/<X>Service.luau` + `Controllers/<X>Controller.luau` + `Shared/Config/<X>Config.luau`
  (config first). Services/controllers are ModuleScripts returning a table with `.Start()`; the Main
  loaders require and spawn them all.
- BridgeNet2 only through `Shared/Modules/Net`: declare names in your config's `Bridges = {...}` list,
  ONE table payload per Fire.
- OOP, one source of truth (no per-script line cap).
- Data through ProfileStore (`ServerStorage.ServerPackages.ProfileStore`); admin commands through Cmdr (F2).

## Growing the kit

When a system here is polished and generic, harvest it back into the kit (`<kit>/systems/<System>/`, kit path
in `KIT.json`; see the kit README) so the next game starts with it.

## Notes: repo AND Obsidian vault, every session (standing rule)

Write notes as you go, not only at the end: game state, decisions, gotchas and TODO in `docs/NOTES.md` (committed).
Generic lessons go to the kit (`skills/roblox-craft/...`), taste to `tastes/<taste>/`. Every note must also show in
the Obsidian vault `C:/RobloxVault/Roblox Notes`: this game's `docs/` is linked there as `Games/<Game Name>`
(first session: `New-Item -ItemType Junction -Path "C:\RobloxVault\Roblox Notes\Games\<Game Name>" -Target "<repo>\docs"`,
add the game's icon to `_scripts/hubs.py` ICON and a card in `Home.md` Active). After adding a doc, run
`python "C:/RobloxVault/Roblox Notes/_scripts/hubs.py"`. At session start, read the vault `Inbox/`.
