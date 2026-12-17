# Cmdr (core)

Admin console built on evaera/Cmdr **v1.12.0**. It opens with F2. Admins are gated by UserId
(`Admins`) **or by group role**: anyone holding a role in `GroupRoles` (default `Developers`) in
`GroupId` (Idle Developers, 360667362) gets Cmdr in every live server. Anyone in a Studio playtest can
use it when `StudioOpen` is on. Gate on the role NAME: Developers is rank 1, the same as Member and Testers. Harvested from Steal Treasure.

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/CmdrConfig.luau` | Admins, StudioOpen, ActivationKeys, DefaultCommands, Denied |
| `ServerScriptService/Game/Services/CmdrService.luau` | registers built-ins, types, commands and the BeforeRun gate |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/CmdrController.luau` | keys + `SetEnabled(admin)` |
| `ServerScriptService/Game/Commands/*.luau` | `givecash`, `setdata`, `getdata`, `resetdata` (definition + `Server` pairs) |

## API

`CmdrService.IsAdmin(player) -> bool`. Use it for any other admin-only feature. It is resolved once
on join (GroupService:GetGroupsAsync) and mirrored to the player's `CmdrAdmin` attribute, which
CmdrController reads. A role change in the group takes effect on the player's next join.

## Commands

- `givecash <players> <amount>`: uses `DataService.AddCash`. A negative amount takes cash away.
- `setdata <players> <key> <value>`: sets a top-level save field, then runs Changed and Sync. The
  value can be `true`/`false`, a number, JSON (`{...}` / `[...]`) or text.
- `getdata <player> [key]`: shows the field, or the whole save, as JSON.
- `resetdata <players>` (alias `wipe`): `DataService.Reset`. It wipes to the Template, keeps the receipt
  ids and kicks the player.
- Other systems ship their own commands in the same folder (Tutorial: `tutorial <players> [step]`).

### Adding a command

Add two files:

- `Commands/<name>.luau`, the definition: `{ Name, Aliases, Description, Group = "Game", Args }`.
- `Commands/<name>Server.luau`, the handler: `function(context, ...args) -> string`.

Commands every game wants: give currency or items, force an event, reset data, restart the tutorial at
a step, force the next timed reset.

## Custom argument types (the trap)

Put them in `ServerScriptService/Game/CmdrTypes/<type>.luau`. CmdrService registers that folder
before the commands, if it exists.

**Cmdr reparents types into the replicated tree, so they run on the server AND the client.** A type
module may require shared config only.

- Take Util from `registry.Cmdr.Util`. Never take it from a path into the server Cmdr package.
- Never require a server module (a Service) from a type.
- **One bad type kills autocomplete for every client.**

```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.SomeConfig)
return function(registry)
	registry:RegisterType("tier", registry.Cmdr.Util.MakeEnumType("tier", Config.TierNames))
end
```

## Bridges

None. Cmdr has its own remotes (`ReplicatedStorage.CmdrClient`).

## Studio requirements

- `ServerStorage.ServerPackages.Cmdr` at **v1.12.0**, from packages. v1.13 uses `const` and string
  requires, which break.

## Testing without UI

From the client:

```lua
ReplicatedStorage.CmdrClient.CmdrFunction:InvokeServer("givecash me 100", {})
```

This runs the real server path, including the admin gate.

## Traps

- Gate by UserId, never by Name. Team-test players are Player1/Player2 with fake ids.
- Note any side effects of test commands on real saves (cash given, data reset).
