local ServerScriptService = game:GetService("ServerScriptService")

local InventoryService = require(ServerScriptService.Game.Services.InventoryService)

return function(_, players: { Player }, item: string, count: number?)
	local done = 0
	for _, player in players do
		if InventoryService.Give(player, item, count or 1) then
			done += 1
		end
	end
	return if done > 0 then ("Gave %s to %d player(s)."):format(item, done) else ("Unknown item %s (or save not loaded)."):format(item)
end
