--[[
	DataConfig — saved player data (DataService on ProfileStore). Bump StoreName to wipe everyone's data
	(a new universe, e.g. moving the game to a group, also starts with empty saves).
	Template holds only the fields the GAME owns; each system defaults its own fields on load
	(DataService.OnPrepare), so adding a system never needs an edit here.
	Key collections by GUID uids (Items[uid] = id) and keep per-item extras in parallel maps.
]]
return {
	-- Bridges this system uses (Net registers them): the snapshot, the client's "listening" ping, setting saves.
	Bridges = { "Snapshot", "Ready", "SaveSettings" },

	StoreName = "Game_v1",
	SlowCallback = 30, -- ms: DataService warns an OnPrepare / OnLoaded / OnSynced callback that blocks the server longer

	Template = {
		Gold = 0, -- the one currency: crypt loot, boss rewards, shops (LootService, InventoryService.AddGold)
		Purchases = {}, -- the last Robux receipt PurchaseIds granted (ShopService; kept on data resets)
	},

	-- The currency DataService.AddCash / Spend work on (a Template field).
	Currency = "Gold",

	-- Versioned migrations (ServerScriptService.Game.Modules.DataMigrations): saves whose DataVersion is
	-- below Version run every migration above it once, in order, on load. Bump it when you add one.
	-- Fields that must NOT apply to old saves stay out of the Template and get initialised on load instead.
	Version = 2, -- 2: Cash renamed to Gold (DataMigrations[2])

	-- Mirrored to Player attributes for the HUD, leaderstats and other services. Attributes replicate to
	-- EVERYONE, so mirror only small values and throttle frequent ones (AddCash's `quiet`).
	Attributes = { "Gold" },

	-- Saved fields the client keeps in ClientState.Data (snapshot-diffed: only changed fields resend).
	-- Systems add their own with DataService.AddSnapshot(key).
	Snapshot = {},

	-- How many receipt ids to remember per player (Roblox retries recent receipts).
	KeepPurchases = 50,

	LoadFailKick = "Your save couldn't load, so we stopped before touching it. Please rejoin.",
	SessionEndKick = "Your save was opened in another server. Please rejoin.",
	ResetKick = "Your data was reset. Rejoin to start fresh!",
}
