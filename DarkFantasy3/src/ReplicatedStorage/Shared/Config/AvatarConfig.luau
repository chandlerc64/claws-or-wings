--[[
	AvatarConfig - every character in DF3 is ONE locked R15 model (AvatarService reads this).

	Why: Chandler rejected the blocky R15 body and the pass-3 rigid sets (run 887). Every player, respawn, shopkeeper
	and NPC look-alike now loads the same proportionate R15 body below, at the same scales, and nothing of a player's
	own avatar (body parts, scales, accessories, animation packs, colours, face, clothing) is read. Armour is rebuilt on
	this exact body (plan item 23); its part sizes, CFrames and joints are exported to art/armor/r15/reference/.

	The body is Roblox's free "Man" R15 body (catalog bundle 238, creator Roblox) with its dynamic head, at Rthro-normal
	proportions. Picked in run 887 over Classic Male v2 / NeoClassic Male v2 (boxy classic shapes) and ROBLOX Boy: it
	has real shoulders, a tapered torso and hands.
]]
return {
	-- Rig type every character must load as. The place's Game Settings > Avatar must say R15 as well
	-- (AvatarService warns once if a character loads as anything else).
	RigType = Enum.HumanoidRigType.R15,

	-- The locked body: HumanoidDescription body-part asset ids. Change these (and re-export the reference) to change
	-- every character at once.
	Body = {
		Torso = 86500008, -- Man Torso
		LeftArm = 86500054, -- Man Left Arm
		RightArm = 86500036, -- Man Right Arm
		LeftLeg = 86500064, -- Man Left Leg
		RightLeg = 86500078, -- Man Right Leg
		Head = 10725826963, -- Man Face - Head (dynamic head: its own face, so Face stays 0)
		Face = 0,
	},
	-- Accessories every character wears (HumanoidDescription accessory blobs). Hair goes under helms and hoods, so the
	-- armour rebuild may empty this.
	Accessories = {
		{ AssetId = 62234425, AccessoryType = Enum.AccessoryType.Hair }, -- Brown Hair (the Man bundle's hair)
	},

	-- Scales of the locked body. BodyTypeScale 1 + ProportionScale 0 = Roblox's "Rthro normal" preset: the body parts
	-- at their authored, realistic proportions. Height/Width/Depth/Head 0.95: the place's avatar height cap clamps this
	-- body to 0.969 on players (LoadCharacterWithHumanoidDescriptionAsync, measured run 887) but not on NPCs built
	-- with CreateHumanoidModelFromDescription, so a value under the cap keeps players and shopkeepers identical.
	-- 
	Scales = {
		HeightScale = 0.95,
		WidthScale = 0.95,
		DepthScale = 0.95,
		HeadScale = 0.95,
		BodyTypeScale = 1,
		ProportionScale = 0,
	},

	-- One skin tone for every character (the head and anything the under-suit does not paint).
	Skin = Color3.fromRGB(198, 150, 118),

	-- Seconds after death before the next character loads. Players.RespawnTime is the engine's own knob; this
	-- service loads characters itself (CharacterAutoLoads = false), so the delay lives here.
	RespawnDelay = 3,

	-- Class ARMOUR: rigid MeshParts welded onto the locked body. Each piece of ServerStorage[OutfitsFolder][<Class>] carries
	-- attribute Part (the body part it rides on) and Offset (its CFrame in that part's space); AvatarService welds it
	-- there. A missing folder or set = no armour worn (the class still applies). The pass-3 blocky sets are parked in
	-- ServerStorage.DF3_ParkedPass3 (unused); the rebuild on the locked body (plan item 23) goes in this folder.
	OutfitsFolder = "ClassArmour",
	-- The classes a player can be (CombatConfig.ClassAttribute = the character's Outfit attribute).
	Outfits = {
		Ironbound = {},
		Wizard = {},
		Rogue = {},
	},
	DefaultClass = "Ironbound", -- class until the player picks one (ClassService) or `outfit <class>` (Cmdr)

	-- Body parts a worn set replaces. The Man body's limbs and torso are chamfered BOXES: a rounded plate or sleeve fitted
	-- to them leaves the box corners standing out along every edge. So each set ships a slim, rounded dark under-layer
	-- (padding / mail / trousers) for every body part it covers, and the body part itself is hidden (Transparency 1)
	-- while the set is worn. "Head" hides the face and the head's accessories (hair) as well: helms and hoods.
	-- Shown again when no set is worn or the class changes. HiddenAttribute marks what was hidden, with its old value.
	HideUnderArmour = {
		HiddenAttribute = "HiddenUnderArmour",
		Parts = {
			Ironbound = {
				"Head", "UpperTorso", "LowerTorso",
				"LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand",
				"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot",
			},
			-- the hands stay: a wizard's bare (under-suit) hands come out of the sleeves
			Wizard = {
				"Head", "UpperTorso", "LowerTorso",
				"LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm",
				"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot",
			},
			-- the hands stay: the under-suit's dark oiled leather reads as gloves
			Rogue = {
				"Head", "UpperTorso", "LowerTorso",
				"LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm",
				"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot",
			},
		},
	},

	-- Under-suit: the body below the head is painted in the class colour (through the character's BodyColors; the head
	-- keeps Skin) and any classic Shirt, Pants or ShirtGraphic is stripped, so no bare body shows between armour pieces
	-- (or, while the armour is being rebuilt, at all). ShopService gives the shopkeepers the same suit. Reapplied on every
	-- class change and respawn. Grim, desaturated, never pure black.
	UnderSuit = {
		Enabled = true,
		Colors = {
			Ironbound = Color3.fromRGB(58, 54, 52), -- dark iron-grey leather
			Wizard = Color3.fromRGB(28, 26, 36), -- near-black cloth, faint violet
			Rogue = Color3.fromRGB(46, 38, 32), -- dark oiled leather
		},
		-- Body part -> BodyColors property that paints it. Hands and feet are included: the sets' gloves and boots cover
		-- them, and bare skin at a cuff would break the look as well.
		Parts = {
			UpperTorso = "TorsoColor3",
			LowerTorso = "TorsoColor3",
			LeftUpperArm = "LeftArmColor3",
			LeftLowerArm = "LeftArmColor3",
			LeftHand = "LeftArmColor3",
			RightUpperArm = "RightArmColor3",
			RightLowerArm = "RightArmColor3",
			RightHand = "RightArmColor3",
			LeftUpperLeg = "LeftLegColor3",
			LeftLowerLeg = "LeftLegColor3",
			LeftFoot = "LeftLegColor3",
			RightUpperLeg = "RightLegColor3",
			RightLowerLeg = "RightLegColor3",
			RightFoot = "RightLegColor3",
		},
		-- Classic clothing instance classes removed from the character (their textures wrap the body parts).
		RemoveClasses = { "Shirt", "Pants", "ShirtGraphic" },
	},

	-- Character attribute holding the outfit name (AvatarService writes it, AvatarController reads it).
	OutfitAttribute = "Outfit",
	-- Attribute put on each worn outfit piece with its piece name (AvatarService takes the old outfit off by it,
	-- AvatarController keeps the pieces on FirstPersonParts drawn in first person).
	ItemAttribute = "OutfitItem",

	-- First person: the arm parts that stay drawn, with the outfit pieces riding on them (the default camera hides the
	-- whole character when zoomed in). Not the upper arms: on the locked Man body they sit beside the eye and, with
	-- their armour hidden (FirstPersonHideOutfit), read as two flat bare slabs filling the bottom corners (run 889).
	FirstPersonParts = { "LeftLowerArm", "LeftHand", "RightLowerArm", "RightHand" },
	-- Outfit pieces (not the body parts under them) that are NOT drawn in first person, by the body part they ride on
	-- (their attribute Part). Big shoulder plates and sleeves fill the screen from the eye; the forearms, hands, legs and
	-- the weapon stay drawn because they are the combat read. Only this player's own view changes (LocalTransparencyModifier);
	-- everyone else still sees the full armour. A part listed here wins over FirstPersonParts.
	FirstPersonHideOutfit = { "Head", "UpperTorso", "LeftUpperArm", "RightUpperArm" },
	FirstPersonDistance = 0.6, -- camera-to-head distance (studs) below which the view counts as first person
}
