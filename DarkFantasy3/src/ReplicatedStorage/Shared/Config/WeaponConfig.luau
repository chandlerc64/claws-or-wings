--[[
	WeaponConfig - the weapon each class holds (WeaponService welds it, WeaponController shows it in first person).

	Models: Forge's Blender props (art/props/combat/<Name>, plan item 14), uploaded as Chandler 2026-12-17, one MeshPart
	each in ServerStorage[Folder]. Every mesh's Grip (the centre of the fist, +Y up the blade/shaft) sits at Grip
	offset from the MeshPart centre (the package README / <Name>_studio.json weld.C1).

	Weld (README): Part0 = the item's Hand (a body part), C0 = the item's C0 or HandC0, C1 = CFrame.new(Grip) * HalfTurn. The Roblox GLB importer turns every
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
			-- Reverse grip: the off-hand dagger lies flat along the OUTSIDE of the left forearm, hilt at the fist,
			-- tip angled 7 degrees out at the elbow. Welded to the forearm, not the hand: Roblox's default run swings the
			-- left arm up to the chin and bends the wrist, so a forward blade on the hand reached the head and a
			-- hand-welded one cut into the forearm (playtest 2026-12-17). Clearance over idle/walk/run in 4
			-- directions: >= 0.018 stud from every body part.
			{
				Mesh = "RogueDagger",
				Hand = "LeftLowerArm",
				C0 = CFrame.new(-0.62, -0.72, 0) * CFrame.Angles(0, 0, math.rad(7)) * CFrame.Angles(0, math.pi / 2, 0),
			},
		},
	},

	-- Grip offset from each MeshPart's centre (studs, mesh-local)
	Grip = {
		IronboundLongsword = Vector3.new(0, -1.48, 0),
		WizardStaff = Vector3.new(0.0029, -0.6139, 0.0004),
		RogueDagger = Vector3.new(0, -0.35, 0),
	},

	-- default C0 on the hand (an item's own C0 replaces it): fist centre, blade out of the thumb side, then a quarter
	-- roll about the blade so the crossguard lies along the knuckles and the EDGE faces where the fist punches. Without
	-- the roll the flat faced the swing (attack clips measured flat-first, edge 0.9+) and the guard crossed the palm.
	HandC0 = CFrame.new(0, -0.06, 0) * CFrame.Angles(-math.pi / 2, 0, 0) * CFrame.Angles(0, math.pi / 2, 0),
	HalfTurn = CFrame.Angles(0, math.pi, 0),

	-- Roblox's own R15 toolnone animation (the arm pose the default Animate script plays while a Tool is held)
	HoldAnimation = 507768375,
	HoldPriority = Enum.AnimationPriority.Action,
	FirstPersonDistance = 1.5, -- camera within this of the head = first person: keep the weapon drawn
}
