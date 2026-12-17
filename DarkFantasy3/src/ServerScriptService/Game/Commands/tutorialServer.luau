-- Restarts the tutorial (TutorialService.Restart) for each player: testing / helping someone stuck. Refused for a player
-- inside a dungeon run.
local ServerScriptService = game:GetService("ServerScriptService")

local TutorialService = require(ServerScriptService.Game.Services.TutorialService)

return function(_, players: { Player }, step: string?)
	for _, player in players do
		local ok, why = TutorialService.Restart(player, step)
		if not ok then
			return `{player.Name}: {why}`
		end
	end
	return ("Restarted the tutorial for %d player(s)."):format(#players)
end
