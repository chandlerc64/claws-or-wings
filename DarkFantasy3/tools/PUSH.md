# Push / diff / install loop

Ports and place live in `tools/kit.json` (`servePort` 34990, `syncPort` 34991, `placeId` 81079930569057).
`new.js` fills the numbers below; if you see `{{...}}`, read them from kit.json. Set `placeId` in kit.json
(and below) the first time you connect to the place (`get_place_info`).

## 0. Start the helper servers (once per session, in the background)

```
node tools/serve.js     # tools/ on 127.0.0.1:34990  (push.lua, diff.lua, install.lua)
node tools/sync.js      # src/   on 127.0.0.1:34991  (GET /list, GET|POST /src/<path>, GET|POST /assets/<path>)
```

Kill stale listeners first - a stale server serves OLD files and the push looks like a no-op:
`Get-NetTCPConnection -LocalPort 34990,34991 | % { Stop-Process -Id $_.OwningProcess }`

## 1. Diff first (always on shared places) - execute_luau, Edit mode

```lua
if game.PlaceId ~= 81079930569057 then return "WRONG PLACE " .. game.PlaceId end
local Http = game:GetService("HttpService")
local was = Http.HttpEnabled
Http.HttpEnabled = true
local ok, log = pcall(function()
	return loadstring(Http:GetAsync("http://127.0.0.1:34990/diff.lua?" .. tick()))()({
		Port = 34991,
		Only = nil, -- { "Name", "Folder/Name" } to limit, like push.js args
		Pull = nil, -- true, or { "<src path>", ... } to write Studio's copy to disk
	})
end)
Http.HttpEnabled = was
return log
```

`CHANGED` = Studio differs from disk. If you didn't make that change (the user or a collaborator did),
pull it (`Pull = { path }`) and re-apply only your edit on disk. Never chain diff + push in one call.
`Pull` OVERWRITES the disk file with Studio's copy, uncommitted edits included: commit your edits first (then
`git diff HEAD~1` shows what Studio had), or diff WITHOUT Pull. CHANGED on a file you just edited is expected.

## 2. Check, then build the bundle

```
node tools/check.js                # lint (selene) + require paths + bridges declared; fix every FAIL
node tools/push.js                 # every script in src/ (packages + systems included)
node tools/push.js Main Net        # only scripts with these names / path endings
```

## 3. Push - execute_luau, Edit mode

```lua
if game.PlaceId ~= 81079930569057 then return "WRONG PLACE " .. game.PlaceId end
local Http = game:GetService("HttpService")
local was = Http.HttpEnabled
Http.HttpEnabled = true
local ok, log = pcall(function()
	return loadstring(Http:GetAsync("http://127.0.0.1:34990/push.lua?" .. tick()))()()
end)
Http.HttpEnabled = was
return log
```

- First push into a place also builds the UI pack `ReplicatedStorage.UiPack` from `assets/ui/GameUI.json`
  (tools/ui_import.lua via sync.js), so BOTH servers must be running. Later pushes skip it while UiPack
  exists; re-import after a pack edit with the snippet in the `tools/ui_import.lua` header.
- Creates missing folders/scripts and sets `.Source`. Never deletes (delete/rename by hand in Studio AND
  on disk). Errors on a class clash, logs `SYNTAX <name>` (still writes).
- `Foo/init.luau` becomes ModuleScript `Foo` with the folder's other files as its children.
- Always restore HttpEnabled (live/group places keep it off on purpose).
- The Studio MCP may be connected to several places: the PlaceId guard is mandatory; retry on a miss.

## 4. Verify

`loadstring(script.Source)` parses, read config values back, then playtest and read the output for the
`[Game] server ready` / `[Game] client ready` lines (their ABSENCE means a Start hung or threw).

## Installing a library without adding it to src/

```
# in a scratch dir: wally.toml with the dependency, then (aftman shim needs an aftman.toml, so call the exe):
<wally> install    # aftman shim, or the exe under ~/.aftman/tool-storage/UpliftGames/wally/<version>/
node tools/install.js <scratch>\Packages ReplicatedStorage/Packages
```

Then run the push snippet with `/install.lua` instead of `/push.lua`. Prefer vendoring into
`src/ReplicatedStorage/Packages/<Lib>/init.luau` (and into RobloxKit `packages/src`) so it's on disk.

## Lint (optional, before a big push)

`<selene>` = `selene` on PATH (aftman) or the exe under `~/.aftman/tool-storage/Kampfkarren/selene/<version>/`.

```
<selene> generate-roblox-std   # once, writes roblox.yml
<selene> src/ServerScriptService src/StarterPlayer src/ReplicatedStorage/Shared tools/push.lua
```

`0 parse errors` on `tools/push.lua` proves every embedded chunk's long bracket is intact.
