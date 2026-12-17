-- Writes one top-level field, then re-mirrors attributes and resends the client snapshot.
local HttpService = game:GetService("HttpService")
local ServerScriptService = game:GetService("ServerScriptService")

local DataService = require(ServerScriptService.Game.Services.DataService)

local function parse(text: string): any
	if text == "true" or text == "false" then
		return text == "true"
	elseif tonumber(text) then
		return tonumber(text)
	elseif text:match("^%s*[%[{]") then
		return HttpService:JSONDecode(text)
	end
	return text
end

return function(_, players: { Player }, key: string, text: string)
	local ok, value = pcall(parse, text)
	if not ok then
		return "Bad JSON: " .. tostring(value)
	end
	local done = 0
	for _, player in players do
		local data = DataService.Get(player)
		if data then
			data[key] = value
			DataService.Changed(player)
			DataService.Sync(player)
			done += 1
		end
	end
	return ("Set %s for %d player(s)."):format(key, done)
end
