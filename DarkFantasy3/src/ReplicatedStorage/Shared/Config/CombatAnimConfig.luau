--[[
	CombatAnimConfig - the class attack animations (CombatAnimController plays them; CombatController says when).

	Clips: Quaternius Universal Animation Library motion (CC0) retargeted to the blocky R15 and finished for combat
	(played in place; per clip wrist lock and arms-out, chosen on the bench: no blade through the body, cuts edge-first) by art/animations/build_attacks.py from attacks_spec.json; the
	KeyframeSequences are built by art/animations/build_keyframes.luau and uploaded as the place owner. One track on
	the real character covers first person (AvatarController draws the arms) and third person, and replicates to
	every other player by itself.

	Per clip: Id = the uploaded Animation (0 = not uploaded yet: the move plays no animation and warns once; a content
	string such as a KeyframeSequenceProvider temp id previews an unpublished clip in a Studio playtest),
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
		IronboundSwing1 = { Id = 107662033124819, Upper = 126758761376708, Hit = 0.18 }, -- Sword_Regular_A: forehand cut
		IronboundSwing2 = { Id = 88135627870163, Upper = 86752570594834, Hit = 0.05 }, -- Sword_Regular_B from its swing (the wind-up crossed the head)
		IronboundSwing3 = { Id = 105735540472199, Upper = 114231777008201, Hit = 0.217 }, -- Sword_Regular_C: heavy finisher
		IronboundBlock = { Id = 109185264226388, Upper = 103258450514019, Speed = 1.5 }, -- Sword_Block: raise the guard, held while blocking
		WizardBolt = { Id = 77945582103702, Upper = 98185474851039, Hit = 0.086 }, -- Punch_Jab: left palm thrust, staff in the right hand
		WizardNova = { Id = 122274047316383, Upper = 116278731107857, Hit = 0.25 }, -- OverhandThrow: both arms slam down
		RogueStab1 = { Id = 72277678106552, Upper = 91506530347011, Hit = 0.114 }, -- Punch_Cross: right dagger stab
		RogueStab2 = { Id = 108515515355282, Upper = 102251722973917, Hit = 0.083 }, -- Punch_Jab: off-hand (reverse grip) jab
		RogueStab3 = { Id = 126755458018469, Upper = 86522230274002, Hit = 0.188 }, -- Sword_Regular_A: rising slash
		RogueStab4 = { Id = 97797085500019, Upper = 136681353101620, Hit = 0.217 }, -- Sword_Regular_C: heavy 4th
		RogueDash = { Id = 123520200888670, Speed = 2.2 }, -- Shield_Dash: shoulder-first burst (full body: the dash moves the legs)
	},
}
