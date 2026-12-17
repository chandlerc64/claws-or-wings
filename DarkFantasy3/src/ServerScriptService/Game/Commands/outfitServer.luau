local ServerScriptService = game:GetService("ServerScriptService")

local AvatarService = require(ServerScriptService.Game.Services.AvatarService)

return function(context, outfitName: string, players: { Player }?)
	local targets = players or { context.Executor }
	for _, player in targets do
		AvatarService.SetOutfit(player, outfitName)
	end
	return ("%d player(s) now wear %s."):format(#targets, outfitName)
end
