# Data (core)

Saved player data on ProfileStore, plus the client's single source of truth (`ClientState`).
Harvested from Steal Treasure's DataService / ClientState.

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/DataConfig.luau` | StoreName, SlowCallback, Template, Currency, Version, Attributes, Snapshot, kick texts |
| `ReplicatedStorage/Shared/Modules/NumberFormat.luau` | `Abbreviate` (1.23K), `Money` ($1.23K), `Rate` ($1.23K/s), `Commas`, `Compact(n, fullBelow)` (12,240 / 306.2K), `Clock` (4:05 / 1:02:03) |
| `ServerScriptService/Game/Services/DataService.luau` | sessions, mirror, sync, receipts |
| `ServerScriptService/Game/Modules/DataMigrations.luau` | `[version] = function(data)` steps |
| `StarterPlayer/StarterPlayerScripts/Game/State/ClientState.luau` | snapshot, settings, event bus, menu registry |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/DataController.luau` | defers `ClientState.Ready()` |

## API (server, `DataService`)

- `Get(p)`: the live save table (nil until loaded). Mutate it directly, then call `Changed(p)` to
  re-mirror attributes and/or `Sync(p)` to resend the client snapshot.
- `AddCash(p, n, quiet?)`, `Spend(p, cost) -> bool`. Spend never yields, so purchases can't race.
  `quiet` skips the attribute write; use it for per-second income and mirror every few seconds.
- `Remember(p, purchaseId)` and `SaveConfirmed(p, purchaseId) -> bool`. These are for the one
  `ProcessReceipt` (the Shop system). Return `PurchaseGranted` only once SaveConfirmed is true.
- `Reset(p)` wipes the save to the Template in place, keeps the receipt ids, runs every `DataMigrations` step
  (like a new player's save), re-runs the OnPrepare callbacks and kicks the player.
- `AddSnapshot(key)` / `AddAttribute(key)` let a system add a saved field to the client snapshot or
  to the attribute mirror.
- Callbacks, each `cb(player, data)`:
  - `OnPrepare` runs synchronously before the first sync. Default your fields and run system migrations here.
  - `OnLoaded` also fires for players who are already loaded.
  - `OnSynced` runs after every sync.
  - `OnLeaving` runs on leave.
  - Any callback that blocks the server longer than `SlowCallback` (30 ms) warns with its source line: on
    join every player in the server feels that frame (Steal A Halloween Egg).
- The player attribute `Loaded = true` is set once the data is ready.

**Register in `Start` before any yield.** The first player can finish loading as soon as
`StartSessionAsync` returns.

## API (client, `ClientState`)

- `ClientState.Data` (the snapshot fields) and `ClientState.Settings`.
- `OnFirst(event, cb)`: like On, but runs before every other listener (+1 Log Rolling restores the world first).
- `On(event, cb)` / `Emit(event, ...)`. Built-in events: `"Data"`, `"Settings"`, `"Menu"` (the name of
  the open menu, or nil).
- `SetSetting(key, value)` fires `SaveSettings`. The Settings system validates and stores it.
- `RegisterMenu(name, open, close)`, `OpenMenu(name, ctx)`, `CloseMenu()`, `ToggleMenu(name)`, `MenuOpen()`.
  Only one menu is open at a time.

## Bridges

Declared in `DataConfig.Bridges`.

`Snapshot` (S->C `{Partial?, Cleared?, ...fields}`; `Cleared` lists the fields set back to nil, which a
merge can't see otherwise), `Ready` (C->S `{}`), `SaveSettings` (C->S, handled by
Settings).

## Config knobs

- `StoreName`: bumping it wipes everyone.
- `Template`: only the game's own fields. Systems default theirs in OnPrepare.
- `Currency`.
- `Version` + `DataMigrations`.
- `Attributes`, `Snapshot`, `KeepPurchases` and the kick texts.

## Studio requirements

- `ServerStorage.ServerPackages.ProfileStore` (from packages).
- Game Settings -> Security -> **Enable Studio Access to API Services**. Without it ProfileStore silently
  uses a mock store and nothing persists.

## Traps

- **Double-load:** an in-flight `loading[player]` flag guards `StartSessionAsync`. Without it the earlier
  call gets nil and kicks a healthy player with "couldn't load". Any yielding, non-idempotent PlayerAdded
  handler needs the same guard.
- A failed load kicks without writing. A player who left mid-load gets `EndSession`.
- Fields that must not apply to old saves stay out of the Template and are initialised on load
  (nil = old save).
- A new saved field needs no migration: default it in the owning system's `OnPrepare`
  (`data.X = data.X or default`). Bump `Version` + add a `DataMigrations` step only to rewrite EXISTING data
  (renames, rescaled numbers). A Reset save runs every step, so write steps that are safe on a Template-fresh save.
- Player attributes replicate to everyone. Throttle frequent ones and let the client HUD predict
  between mirrors.
- To debug persistence, read the record first:
  `DataStoreService:GetDataStore(StoreName):GetAsync(tostring(userId))`. No `MetaData.ActiveSession`
  means it is not a session lock.
- Firing bridges from an execute_luau `require` creates a second BridgeNet2 instance. Test through
  real paths instead (Cmdr, client input).
