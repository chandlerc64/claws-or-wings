--[[
	AvatarConfig - every player spawns on the default BLOCKY R15 body (AvatarService reads this).

	Why: armour and clothing are fitted to ONE body, the official blocky R15 measured in
	`art/avatar_fit/reference/r15_blocky_official.json` (head 1.159, torso 1.943 x 1.698 x 1.004, arms at x +-1.5,
	legs at x +-0.5, hip height 2.192). Rthro, Slender, Woman and custom bundles, and any height/width/proportion
	sliders, are replaced, so every piece built for that reference fits every player.

	What a player keeps from their own avatar is listed in Keep. The body and its scales are never kept.
]]
return {
	-- Rig type every character must load as. The place's Game Settings > Avatar must say R15 as well
	-- (AvatarService warns at start if StarterPlayer.GameSettingsAvatar says otherwise).
	RigType = Enum.HumanoidRigType.R15,

	-- Scales of the blocky reference body = a fresh HumanoidDescription's defaults. Measured in Studio 2026-12-16:
	-- these give exactly the reference's part sizes (torso 1.943 x 1.698, hip 2.192); BodyTypeScale 0 /
	-- ProportionScale 0 give a different body (torso 2.0 x 1.6, hip 2.0) that the armour is NOT fitted to.
	Scales = {
		HeightScale = 1,
		WidthScale = 1,
		DepthScale = 1,
		HeadScale = 1,
		BodyTypeScale = 0.3,
		ProportionScale = 1,
	},

	-- Parts of the player's own avatar carried onto the blocky body.
	Keep = {
		Colors = true, -- skin / body part colours
		Face = true, -- face decal
		Clothing = true, -- classic Shirt, Pants, T-shirt
		Accessories = true, -- hats, hair, face items, layered clothing (layered pieces re-fit to the blocky body)
		Animations = false, -- false = Roblox's default walk/run/idle, so animation packs (Rthro, Ninja...) never mix in
	},

	-- Skin colour for a player whose avatar could not be read from Roblox (web call failed): a plain blocky body.
	FallbackSkin = Color3.fromRGB(234, 184, 146),

	-- Seconds after death before the next character loads. Players.RespawnTime is the engine's own knob; this
	-- service loads characters itself (CharacterAutoLoads = false), so the delay lives here.
	RespawnDelay = 3,
}
