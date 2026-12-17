--[[
	CombatAnimConfig - the class attack animations (CombatAnimController plays them; CombatController says when).

	Clips: Quaternius Universal Animation Library motion (CC0) retargeted to the blocky R15 and finished for combat
	(wrists on the forearm line, played in place) by art/animations/build_attacks.py from attacks_spec.json; the
	KeyframeSequences are built by art/animations/build_keyframes.luau and uploaded as the place owner. One track on
	the real character covers first person (AvatarController draws the arms) and third person, and replicates to
	every other player by itself.

	Per clip: Id = the uploaded Animation (0 = not uploaded yet: the move plays no animation and warns once),
	Upper = the waist-up version played while walking (legs keep walking), Hit = clip seconds where the weapon lands
	(build_attacks.py prints it). A clip with a Hit plays at speed Hit / the move's CombatConfig Windup, so the blade
	lands on the server's damage tick and CombatFx's sound and burst; a clip without one plays at its Speed.
]]
return {
	Priority = Enum.AnimationPriority.Action3, -- above WeaponConfig.HoldPriority (the toolnone arm pose)
	FadeIn = 0.05,
	FadeOut = 0.2,
	SpeedRange = { 0.5, 2.5 }, -- clamp on Hit / Windup
	Moving = 0.5, -- studs/s of ground speed above which the Upper clip plays
	HoldAttribute = "Blocking", -- character attribute (CombatService) that holds a Hold clip on its last frame

	Classes = { -- move -> clip names; Attack lists one clip per combo step (CombatConfig Chain order)
		Ironbound = { Attack = { "IronboundSwing1", "IronboundSwing2", "IronboundSwing3" }, Hold = "IronboundBlock" },
		Wizard = { Attack = { "WizardBolt" }, Ability = "WizardNova" },
		Rogue = { Attack = { "RogueStab1", "RogueStab2", "RogueStab3", "RogueStab4" }, Ability = "RogueDash" },
	},

	Clips = {
		IronboundSwing1 = { Id = 0, Upper = 0, Hit = 0.18 }, -- Sword_Regular_A: forehand cut
		IronboundSwing2 = { Id = 0, Upper = 0, Hit = 0.182 }, -- Sword_Regular_B: backhand return
		IronboundSwing3 = { Id = 0, Upper = 0, Hit = 0.217 }, -- Sword_Regular_C: heavy finisher
		IronboundBlock = { Id = 0, Upper = 0, Speed = 1.5 }, -- Sword_Block: raise the guard, held while blocking
		WizardBolt = { Id = 0, Upper = 0, Hit = 0.086 }, -- Punch_Jab: left palm thrust, staff in the right hand
		WizardNova = { Id = 0, Upper = 0, Hit = 0.25 }, -- OverhandThrow: both arms slam down
		RogueStab1 = { Id = 0, Upper = 0, Hit = 0.114 }, -- Punch_Cross: right dagger stab
		RogueStab2 = { Id = 0, Upper = 0, Hit = 0.083 }, -- Punch_Jab: off-hand (reverse grip) jab
		RogueStab3 = { Id = 0, Upper = 0, Hit = 0.112 }, -- Sword_Regular_B: quick slash
		RogueStab4 = { Id = 0, Upper = 0, Hit = 0.111 }, -- Melee_Hook: lunging hook, the heavy 4th
		RogueDash = { Id = 0, Speed = 1.6 }, -- Sword_Dash: low lunge (full body: the dash moves the legs)
	},
}
