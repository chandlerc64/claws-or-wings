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
		-- hats, hair, face items, layered clothing. false: every character wears a class outfit (Outfits below), and
		-- the player's own hair and hats poke through its helms and hoods and stack over its cages.
		Accessories = false,
		Animations = false, -- false = Roblox's default walk/run/idle, so animation packs (Rthro, Ninja...) never mix in
	},

	-- Skin colour for a player whose avatar could not be read from Roblox (web call failed): a plain blocky body.
	FallbackSkin = Color3.fromRGB(234, 184, 146),

	-- Seconds after death before the next character loads. Players.RespawnTime is the engine's own knob; this
	-- service loads characters itself (CharacterAutoLoads = false), so the delay lives here.
	RespawnDelay = 3,

	-- Class outfits: rigid pieces, one MeshPart per blocky R15 body part, baked in Blender (art/armor/blocky) and
	-- built into ServerStorage[OutfitsFolder][<Class>] by tools/studio_import/build_outfits.luau. Each piece carries
	-- attribute Part (the body part it rides on) and Offset (its CFrame in that part's space); AvatarService welds it
	-- there. Rigid pieces follow the joints exactly, so nothing deforms walking or jumping. The keys here are the
	-- classes a player can wear (Voidcrystal is in the folder too, but it is a showcase set, not a class).
	-- The old layered accessories are parked in ServerStorage.DF3_Outfits (unused).
	OutfitsFolder = "ClassOutfits",
	Outfits = {
		Ironbound = {},
		Wizard = {},
		Rogue = {},
	},
	DefaultOutfit = "Ironbound", -- every spawned character wears this until `outfit <class>` (Cmdr) changes it

	-- Character attribute holding the outfit name (AvatarService writes it, AvatarController reads it).
	OutfitAttribute = "Outfit",
	-- Attribute put on each worn outfit piece with its piece name (AvatarService takes the old outfit off by it,
	-- AvatarController keeps the pieces on FirstPersonParts drawn in first person).
	ItemAttribute = "OutfitItem",

	-- First person: the arm parts that stay drawn, with the outfit pieces riding on them (the default camera hides the
	-- whole character when zoomed in).
	FirstPersonParts = { "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand" },
	FirstPersonDistance = 0.6, -- camera-to-head distance (studs) below which the view counts as first person
}
