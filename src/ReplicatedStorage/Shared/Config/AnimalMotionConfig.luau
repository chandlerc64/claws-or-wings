--[[
	AnimalMotionConfig - every knob of the animals' code-driven animation (Shared/Modules/AnimalPose, run on every
	client by AnimalMotionController for every player's animal). Degrees and studs at model scale 1 (studs grow with
	the animal); seconds; Hz.
	Rig contract (tools/import_animals.luau, kept by Forge's remodels): Motor6Ds named after their part, joint frames
	unrotated, front -Z, up +Y, the L parts on -X. So X = pitch (+ swings a leg forward, lifts a head), Y = yaw,
	Z = roll (a LEFT wing goes up with -Z). Wing poses are written for the LEFT wing; the right wing mirrors them.
	Joints a rig does not have are skipped, so a new animal only needs a row (or falls back to Default by kind).
	  Plan    "Quad" (four legs: LegFL/FR/BL/BR, Body1/Body2, Head, Ears, Tail chain) or "Bird" (LegL/R, Wing*1-3)
	  Gait    Quad: "Trot" (diagonal pairs; a gallop at run) or "Hop" (rabbit bound). Bird: "Hop" or "Strut"
	  Stride  studs one gait cycle covers: cadence = ground speed / (Stride x scale)
]]
local Fold = { -- a perched bird's wings, LEFT side: Wing1 turned to lie along the body (span back, leading edge up),
	-- Wing2 folded back over it, Wing3 back again (a Z fold, Forge's fold spec). { X, Y, Z } applied as Y, then X, then Z
	Wing1 = { 88, 84, -6 },
	Wing2 = { 0, 172, 8 },
	Wing3 = { 0, -170, -8 },
}

return {
	Smooth = 10, -- how fast blends (moving, running, air, flap) chase their targets: 1 - e^(-Smooth x dt) per frame
	MoveAt = 0.6, -- studs/s of ground speed before the legs move
	Run = { From = 0.6, To = 0.95 }, -- fraction of Humanoid.WalkSpeed where the walk turns into the run (full speed
	-- on a keyboard = run; a half-pushed thumbstick or the speed-up = walk)
	Ray = 12, -- studs a bird looks down for the ground (landing flare)
	Body = "AnimalBody", -- the Model AnimalBodyService puts in each character; its attribute "Animal" is the id
	Attributes = { Xp = "EvoXp" }, -- player attribute that rises on every bite (GrowService): the eat moment

	Eat = { Time = 0.55 }, -- a bite (the player's EvoXp went up): head dips, chews
	Hurt = { Time = 0.4 }, -- lost health: a flinch

	Animals = {
		Mouse = {
			Plan = "Quad", Gait = "Trot", Stride = 1.1,
			Swing = 30, RunSwing = 44, Bob = 0.05, RunPitch = 5, Spine = 6,
			Head = { Nod = 4, Look = 18, LookHz = 0.35, EatDip = 55, Drop = 0.14, Chew = 5 },
			Tail = { Sway = 14, Hz = 1.1, Lag = 0.7, Lift = 10 },
			Breath = 0.015, Air = { Reach = 30, Pitch = 12 },
		},
		Rabbit = {
			Plan = "Quad", Gait = "Hop", Stride = 2.6,
			Swing = 34, RunSwing = 50, Hop = 0.45, RunHop = 0.75, HopPitch = 14, Spine = 8,
			Head = { Nod = 3, Look = 22, LookHz = 0.3, EatDip = 50, Drop = 0.2, Chew = 6 },
			Tail = { Sway = 6, Hz = 2, Lag = 0, Lift = 8 },
			Ears = { Twitch = 16, Every = { 1.5, 4 }, Back = 26 },
			Breath = 0.02, Air = { Reach = 34, Pitch = 14 },
		},
		Fox = {
			Plan = "Quad", Gait = "Trot", Stride = 3.2,
			Swing = 26, RunSwing = 42, Bob = 0.09, RunPitch = 6, Spine = 7,
			Head = { Nod = 3, Look = 20, LookHz = 0.25, EatDip = 58, Drop = 0.3, Chew = 5 },
			Tail = { Sway = 12, Hz = 0.7, Lag = 0.55, Lift = 12 },
			Ears = { Twitch = 12, Every = { 2, 5 }, Back = 22 },
			Breath = 0.025, Air = { Reach = 36, Pitch = 12 },
		},
		Wolf = { -- tall legs: the eat crouches (front legs splay, shoulders sink) so the muzzle reaches the ground
			Plan = "Quad", Gait = "Trot", Stride = 4.4,
			Swing = 24, RunSwing = 40, Bob = 0.1, RunPitch = 5, Spine = 6,
			Head = { Nod = 3, Look = 16, LookHz = 0.2, EatDip = 58, Drop = 0.2, Chew = 4 },
			Tail = { Sway = 8, Hz = 0.55, Lag = 0.6, Lift = 8 },
			Ears = { Twitch = 10, Every = { 2.5, 6 }, Back = 20 },
			Crouch = { Sink = 0.22 }, -- studs the shoulders sink during a bite (scale 1); body pitch + leg splay follow
			Breath = 0.03, Air = { Reach = 34, Pitch = 10 },
		},
		Boar = { -- short heavy trot; the snout already reaches the ground
			Plan = "Quad", Gait = "Trot", Stride = 3.0,
			Swing = 22, RunSwing = 36, Bob = 0.06, RunPitch = 4, Spine = 4,
			Head = { Nod = 4, Look = 12, LookHz = 0.2, EatDip = 40, Drop = 0.15, Chew = 7 },
			Tail = { Sway = 24, Hz = 2.2, Lag = 0.3, Lift = 0 },
			Ears = { Twitch = 14, Every = { 1.5, 4 }, Back = 16 },
			Breath = 0.03, Air = { Reach = 26, Pitch = 8 },
		},
		Sparrow = {
			Plan = "Bird", Gait = "Hop", Stride = 0.9, Hop = 0.22, Swing = 22,
			Head = { Snap = { 0.35, 1.1 }, Look = 40, Peck = 42 },
			Tail = { Flick = 16, Every = { 0.8, 2.5 } },
			Flap = { Hz = 9, Up = 42, Down = 30, Lag = 0.7, Takeoff = 1.5 },
			Glide = { Dihedral = 8, Sway = 3, Hz = 0.8 },
			Flare = { Wing = 34, Sweep = 22, Legs = 34, Pitch = 18, Dist = 3 },
			Air = { Tuck = 62, Pitch = 16, Bank = 22 },
			Fold = Fold,
		},
		Crow = {
			Plan = "Bird", Gait = "Strut", Stride = 1.6, Swing = 28, Thrust = 0.12,
			Head = { Snap = { 0.6, 1.8 }, Look = 34, Peck = 38 },
			Tail = { Flick = 10, Every = { 1.5, 4 } },
			Flap = { Hz = 4.2, Up = 46, Down = 34, Lag = 0.6, Takeoff = 1.6 },
			Glide = { Dihedral = 10, Sway = 4, Hz = 0.5 },
			Flare = { Wing = 38, Sweep = 24, Legs = 36, Pitch = 20, Dist = 4 },
			Air = { Tuck = 64, Pitch = 14, Bank = 26 },
			Fold = Fold,
		},
		Owl = { -- big slow wingbeats, long glides
			Plan = "Bird", Gait = "Hop", Stride = 1.4, Hop = 0.18, Swing = 18,
			Head = { Snap = { 0.9, 2.6 }, Look = 70, Peck = 34 },
			Tail = { Flick = 8, Every = { 2, 5 } },
			Flap = { Hz = 3.2, Up = 44, Down = 34, Lag = 0.5, Takeoff = 1.5 },
			Glide = { Dihedral = 6, Sway = 3, Hz = 0.35 },
			Flare = { Wing = 40, Sweep = 26, Legs = 40, Pitch = 22, Dist = 5 },
			Air = { Tuck = 60, Pitch = 12, Bank = 28 },
			Fold = Fold,
		},
	},
	Default = { Land = "Fox", Flying = "Crow" }, -- animals without a row move like these (by AnimalConfig kind)
}
