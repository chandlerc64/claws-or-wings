local ServerStorage = game:GetService("ServerStorage")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

return function(context, players: { Player }?)
	local targets = players or game:GetService("Players"):GetPlayers()
	local lines: { string } = {}

	for _, player in targets do
		local character = player.Character
		local outfit = character and character:GetAttribute(AvatarConfig.OutfitAttribute)

		if not outfit then
			table.insert(lines, `[{player.Name}] no Outfit attribute`)
			continue
		end

		local expectedFolder = ServerStorage:FindFirstChild(AvatarConfig.OutfitsFolder)
		local expectedSet = expectedFolder and expectedFolder:FindFirstChild(outfit)
		local expectedCount = expectedSet and #expectedSet:GetChildren() or 0

		local pieces: { Instance } = {}
		if character then
			for _, child in character:GetDescendants() do
				if child:GetAttribute(AvatarConfig.ItemAttribute) then
					table.insert(pieces, child)
				end
			end
		end

		table.insert(
			lines,
			(`[{player.Name}] Outfit=%s | pieces=%d/%d`):format(tostring(outfit), #pieces, expectedCount)
		)
		if not expectedSet then
			table.insert(lines, `  WARN: no set ServerStorage.{AvatarConfig.OutfitsFolder}/{outfit}`)
		end

		for _, piece in pieces do
			local hasWeld = piece:IsA("BasePart") and piece:FindFirstChildOfClass("Weld") ~= nil
			if not hasWeld then
				table.insert(lines, `  WARN: {piece.Name} has no Weld`)
			end
		end

		if expectedCount > 0 and #pieces ~= expectedCount then
			table.insert(
				lines,
				(`  WARN: piece count mismatch (expected %d from ServerStorage.ClassOutfits/%s)`):format(
					expectedCount,
					tostring(outfit)
				)
			)
		end
	end

	return table.concat(lines, "\n")
end
