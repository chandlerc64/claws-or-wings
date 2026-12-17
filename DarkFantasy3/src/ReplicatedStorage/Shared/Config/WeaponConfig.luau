--[[
	WeaponConfig - the weapon each class holds (WeaponService welds it, WeaponController shows it in first person).

	Models: Forge's Blender props (art/props/combat/<Name>, plan item 14), uploaded as Chandler 2026-12-17, one MeshPart
	each in ServerStorage[Folder]. Every mesh's Grip (the centre of the fist, +Y up the blade/shaft) sits at Grip
	offset from the MeshPart centre (the package README / <Name>_studio.json weld.C1).

	Weld (README): Part0 = the hand, C0 = HandC0, C1 = CFrame.new(Grip) * HalfTurn. The Roblox GLB importer turns every
	mesh a half turn about Y (NOTES session 14: imported centres have x/z negated), so HalfTurn puts the edge and the
	flat back the way Forge built them.

	Hold: while a weapon is held, the local character plays Roblox's default R15 "toolnone" pose (the right arm raised
	forward, as when holding any Tool), so the blade or staff stands up in front of you: in view in first person and
	clear of the body in third. The left (second dagger) arm keeps its normal swing.
]]
return {
	Folder = "DF3_Weapons", -- ServerStorage folder with one MeshPart per weapon
	ModelName = "Weapon", -- the Model holding the welded weapon parts on the character

	-- class (CombatConfig.ClassAttribute on the character) -> what it holds in which hand
	ByClass = {
		Ironbound = { { Mesh = "IronboundLongsword", Hand = "RightHand" } },
		Wizard = { { Mesh = "WizardStaff", Hand = "RightHand" } },
		Rogue = {
			{ Mesh = "RogueDagger", Hand = "RightHand" },
			{ Mesh = "RogueDagger", Hand = "LeftHand" },
		},
	},

	-- Grip offset from each MeshPart's centre (studs, mesh-local)
	Grip = {
		IronboundLongsword = Vector3.new(0, -1.48, 0),
		WizardStaff = Vector3.new(0.0029, -0.6139, 0.0004),
		RogueDagger = Vector3.new(0, -0.35, 0),
	},

	HandC0 = CFrame.new(0, -0.06, 0) * CFrame.Angles(-math.pi / 2, 0, 0), -- fist centre, blade out of the thumb side
	HalfTurn = CFrame.Angles(0, math.pi, 0),

	-- Roblox's own R15 toolnone animation (the arm pose the default Animate script plays while a Tool is held)
	HoldAnimation = 507768375,
	HoldPriority = Enum.AnimationPriority.Action,
	FirstPersonDistance = 1.5, -- camera within this of the head = first person: keep the weapon drawn
}
