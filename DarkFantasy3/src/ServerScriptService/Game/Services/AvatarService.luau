--[[
	AvatarService - every player spawns on the default BLOCKY R15 body (AvatarConfig).

	The service owns character loading (Players.CharacterAutoLoads = false):
	  join     -> wait until the player's device has loaded (Player.Presence = Connected), read their avatar once,
	              rebuild it on a blank (blocky) HumanoidDescription keeping only AvatarConfig.Keep, load it
	  death    -> AvatarConfig.RespawnDelay later, load the same description again
	  AvatarService.Respawn(player) loads a fresh character now (round resets, teleports home, admin).
	  AvatarService.Blocky(userId)  the blocky description for any user id (NPC look-alikes, previews).

	Body parts and scales are never taken from the player, so every armour or clothing piece fitted to the blocky
	reference (art/avatar_fit/reference/r15_blocky_official.json) fits every character.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local COLOR_FIELDS = { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" }
local CLOTHING_FIELDS = { "Shirt", "Pants", "GraphicTShirt" }
local ANIMATION_FIELDS = {
	"IdleAnimation",
	"WalkAnimation",
	"RunAnimation",
	"JumpAnimation",
	"FallAnimation",
	"ClimbAnimation",
	"SwimAnimation",
	"MoodAnimation",
}

local AvatarService = {}

local descriptions: { [Player]: HumanoidDescription } = {}

local function plainBody(): HumanoidDescription
	local blocky = Instance.new("HumanoidDescription")
	for field, value in AvatarConfig.Scales do
		blocky[field] = value
	end
	for _, field in COLOR_FIELDS do
		blocky[field] = AvatarConfig.FallbackSkin
	end
	return blocky
end

-- The player's own avatar on the blocky body: a fresh description (body parts 0 = blocky) with the kept fields copied.
function AvatarService.Blocky(userId: number): HumanoidDescription
	local blocky = plainBody()
	local ok, own = pcall(Players.GetHumanoidDescriptionFromUserIdAsync, Players, userId)
	if not ok then
		warn(`[AvatarService] avatar of {userId} unreadable, plain blocky body: {own}`)
		return blocky
	end
	local keep = AvatarConfig.Keep
	if keep.Colors then
		for _, field in COLOR_FIELDS do
			blocky[field] = own[field]
		end
	end
	if keep.Face then
		blocky.Face = own.Face
	end
	if keep.Clothing then
		for _, field in CLOTHING_FIELDS do
			blocky[field] = own[field]
		end
	end
	if keep.Accessories then
		blocky:SetAccessories(own:GetAccessories(true), true)
	end
	if keep.Animations then
		for _, field in ANIMATION_FIELDS do
			blocky[field] = own[field]
		end
	end
	own:Destroy()
	return blocky
end

function AvatarService.Respawn(player: Player)
	local description = descriptions[player]
	if not description or player.Parent ~= Players then
		return
	end
	player:LoadCharacterWithHumanoidDescriptionAsync(description)
end

local warnedRig = false

local function watchDeath(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	-- StarterPlayer.GameSettingsAvatar is RobloxScript-only (game scripts error reading it), so the rig check
	-- looks at the character that actually loaded.
	if humanoid.RigType ~= AvatarConfig.RigType and not warnedRig then
		warnedRig = true
		warn(`[AvatarService] characters load as {humanoid.RigType.Name}: set Game Settings > Avatar to R15`)
	end
	humanoid.Died:Once(function()
		task.wait(AvatarConfig.RespawnDelay)
		if player.Character == character then
			AvatarService.Respawn(player)
		end
	end)
end

local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(character)
		watchDeath(player, character)
	end)
	while player.Presence ~= Enum.PlayerPresence.Connected and player.Parent == Players do
		task.wait(0.1)
	end
	if player.Parent ~= Players then
		return
	end
	descriptions[player] = AvatarService.Blocky(player.UserId)
	AvatarService.Respawn(player)
end

function AvatarService.Start()
	Players.CharacterAutoLoads = false
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(function(player)
		local description = descriptions[player]
		descriptions[player] = nil
		if description then
			description:Destroy()
		end
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end
end

return AvatarService
