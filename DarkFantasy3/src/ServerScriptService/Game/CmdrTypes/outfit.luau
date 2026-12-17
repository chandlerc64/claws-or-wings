-- Cmdr type "outfit": one of AvatarConfig.Outfits (autocompletes in the F2 console).
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

return function(registry)
	local names = {}
	for name in AvatarConfig.Outfits do
		table.insert(names, name)
	end
	table.sort(names)
	registry:RegisterType("outfit", registry.Cmdr.Util.MakeEnumType("outfit", names))
end
