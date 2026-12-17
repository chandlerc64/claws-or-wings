--[[
	FootstepConfig - footsteps by floor material (FootstepController, client only): every player character near the
	camera steps once per Stride studs it travels on the ground, playing the AudioConfig sound for the material under
	it (Humanoid.FloorMaterial: a part's Material, or the terrain material), 3D at its feet.
	Floors are read by material, so give walkable colliders the right Material (a tavern floor collider = Wood).
	Roblox's own footstep loop (RbxCharacterSounds' "Running" sound in the HumanoidRootPart) is silenced.
]]
return {
	Stride = 5.2, -- studs between steps (walk speed 16 = a step every ~0.33 s, close to the default run cycle)
	MinSpeed = 4, -- studs/s: slower is standing still (no steps)
	Range = 60, -- studs from the camera: characters farther away take no steps
	Default = "StepStone", -- stone, slate, cobblestone, brick, plastic and every material not listed below
	Materials = { -- Enum.Material name -> AudioConfig sound
		Wood = "StepWood",
		WoodPlanks = "StepWood",
		Grass = "StepDirt",
		LeafyGrass = "StepDirt",
		Ground = "StepDirt",
		Mud = "StepDirt",
		Sand = "StepDirt",
		Snow = "StepDirt",
		Fabric = "StepSoft",
		Water = "StepWater",
	},
	MuteDefault = "Running", -- the default footstep Sound's name under the HumanoidRootPart
}
