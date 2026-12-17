--[[
	DataMigrations — one function per DataConfig.Version step: [version] = function(data) ... end.
	DataService runs every step above a save's DataVersion once, in order, right after Reconcile.
	Never edit or remove a published step; add the next one and bump DataConfig.Version.
	Patterns that worked (Steal Treasure):
	  rescale an economy        [2] = function(data) data.Cash *= 1000 end
	  rename retired ids        for uid, id in data.Items do data.Items[uid] = Renamed[id] or id end
	  remap tiers               data.Tier = ({ 1, 2, 2, 3 })[data.Tier] or 1
	  drop a replaced field     data.OldField = nil
]]
return {
	-- Loot and progression: the kit's Cash became the game's Gold (Reconcile already added Gold = 0).
	[2] = function(data)
		data.Gold += data.Cash or 0
		data.Cash = nil
	end,
}
