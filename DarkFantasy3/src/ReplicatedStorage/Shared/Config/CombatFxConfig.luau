--[[
	CombatFxConfig - what every attack, spell and hit sounds and looks like (CombatFxController).
	Sounds are AudioConfig names (a list plays as layers); effects are VFXKit burst layers (Effects below).

	CombatController hands CombatFx every CombatEvent payload, and its own predicted actions (your swing, cast and dash
	play the moment you press, so they never wait for the server); EnemyController hands it every EnemyEvent payload.
	Your own actions play 2D (in your head); everybody else's play 3D at their character.
	CombatController still draws the attack itself (slash arcs, bolts, the nova ring, damage numbers, hit flash, screen
	edges, shake); CombatFx adds the sound and the impact burst on top.
]]
local rgb = Color3.fromRGB

local function easeOut(k)
	return { { 0, 0 }, { 0.05, 0.45 * k }, { 0.12, 0.7 * k }, { 0.25, 0.86 * k }, { 0.5, 0.95 * k }, { 1, k } }
end

return {
	-- THE blood switch (the Roblox content-maturity questionnaire answer depends on it, see docs/PUBLISH.md "Blood / gore").
	-- true  = Rogue hits and crits and the player-hurt spray show red blood bursts (BloodSlash, BloodSlashBig, BloodSpray).
	-- false = no red anywhere in the hit effects: CombatFxController swaps each of those bursts for its entry in NoBlood
	--         below (grey-white iron sparks / grey dust, short life). Sounds, damage numbers and enemy bursts are unchanged
	--         (the undead's Ichor is dark green-black bile, not blood).
	Blood = true,
	-- Burst name -> the burst used instead while Blood is false. Any new red burst must be listed here.
	NoBlood = { BloodSlash = "DullSparks", BloodSlashBig = "DullSparksBig", BloodSpray = "DustPuff" },

	-- Per class: the attack sound, what a landed hit adds, and its impact burst. Combo = the last swing of a chain
	-- plays HeavyPitch (a lower, heavier whoosh).
	Classes = {
		Ironbound = { Swing = { "SwordSwing" }, Hit = { "SwordHit" }, HitFx = "SteelSparks", CritFx = "SteelSparksBig" },
		Rogue = { Swing = { "DaggerSwing" }, Hit = { "DaggerHit" }, HitFx = "BloodSlash", CritFx = "BloodSlashBig" },
		Wizard = { Swing = { "BoltCast" }, Hit = { "MagicZap" }, HitFx = "VoidSpark", CritFx = "VoidSpark" }, -- the bolt's own impact is BoltEnd
	},
	HeavyPitch = 0.82,

	-- Per target (the enemy's EnemyType attribute; the training dummy by its CombatConfig.Dummy.Tag): the body layer
	-- under every hit, the wind-up call, the strike / lunge sound, the death sound and burst.
	Targets = {
		CryptGhoul = { Hit = { "FleshThud" }, HitFx = "Ichor", Windup = { "GhoulGrowl" }, Strike = { "EnemySwipe" }, Death = { "BodyFall" } },
		CryptGhoulBrute = { Hit = { "FleshThud" }, HitFx = "Ichor", Windup = { "BruteGrowl" }, Strike = { "EnemySwipe" }, Death = { "BodyFall", "BruteDeath" } },
		BoneArcher = { Hit = { "BoneHit" }, HitFx = "BoneChips", Windup = {}, Strike = {}, Death = { "BoneClatter" }, DeathFx = "BoneBurst" },
		CryptWraith = { Hit = { "GhostHit" }, HitFx = "GhostWisp", Windup = { "WraithShriek" }, Strike = {}, Lunge = { "WraithLunge" }, Death = { "WraithFade" }, DeathFx = "WraithBurst" },
		DrownedThrall = { Hit = { "FleshThud" }, HitFx = "Ichor", Windup = { "GhoulGrowl" }, Strike = { "EnemySwipe" }, Death = { "BodyFall" } },
		OssuaryCrawler = { Hit = { "BoneHit" }, HitFx = "BoneChips", Windup = {}, Strike = {}, Lunge = { "WraithLunge" }, Death = { "BoneClatter" }, DeathFx = "BoneBurst" },
		DrownedArcher = { Hit = { "BoneHit" }, HitFx = "BoneChips", Windup = {}, Strike = {}, Death = { "BoneClatter" }, DeathFx = "BoneBurst" },
		Bellwarden = { Hit = { "FleshThud" }, HitFx = "Ichor", Windup = { "BruteGrowl" }, Strike = {}, Slam = { "GuardBreak", "NovaBoom" }, SlamFx = "SlamDust",
			Death = { "BodyFall", "BruteDeath" } },
		TrainingDummy = { Hit = { "DummyHit" }, HitFx = "WoodChips", Windup = {}, Strike = { "EnemySwipe" }, Death = {} },
	},

	-- Player-side moments.
	Bolt = { Sounds = { "BoltHit" }, Fx = "VoidBurst" }, -- where a wizard bolt ends (enemy, wall or range)
	Nova = { Sounds = { "Nova", "NovaBoom" }, Fx = "NovaBurst" },
	Block = { Sounds = { "Block" }, Fx = "BlockSparks" }, -- a frontal hit the shield took
	GuardBreak = { Sounds = { "GuardBreak" }, Fx = "GuardShatter" },
	Hurt = { Sounds = { "PlayerHurt" }, Fx = "BloodSpray" }, -- a player took a hit (not blocked)
	Dodge = { Sounds = { "Dodge" } }, -- the rogue's dash
	Dodged = { Sounds = { "Dodge" } }, -- a hit passed through the dash
	Arrow = { Loose = { "ArrowLoose" }, Impact = { "ArrowImpact" } },
	CritPitch = 0.9, -- crits play the hit layers a little lower
	DeathAt = 0.55, -- share of the death animation (EnemyEvent Death.Delay) when the death sound and burst play: the body lands

	FxLife = 2, -- seconds an impact holder lives

	-- Impact bursts: VFXKit emitter specs (Emit = { count, delay }), built at the hit and fired once.
	Effects = {
		SteelSparks = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.12, Size = easeOut(3), Fade = "impact", Color = rgb(235, 238, 245), Bright = 1.5, Z = 1 },
			{ Name = "Sparks", Tex = "spark", Emit = { 16 }, Life = { 0.18, 0.35 }, Size = { { 0, 0.55, 0.2 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(255, 226, 170), Bright = 4, Speed = { 22, 48 }, Drag = 9, Spread = 70, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -30, 0) },
			{ Name = "Streak", Tex = "streak", Emit = { 3 }, Life = 0.14, Size = { { 0, 2.2 }, { 1, 0.4 } }, Color = rgb(214, 222, 235), Bright = 2, Speed = { 6, 10 },
				Spread = 40, Orient = "VelocityParallel", Fade = "out" },
		},
		SteelSparksBig = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.16, Size = easeOut(5), Fade = "impact", Color = rgb(255, 236, 200), Bright = 2, Z = 1 },
			{ Name = "Ring", Tex = "ring", Emit = { 1 }, Life = 0.25, Size = easeOut(6), Fade = "out", Color = rgb(214, 222, 235), Bright = 1.5 },
			{ Name = "Sparks", Tex = "spark", Emit = { 30 }, Life = { 0.2, 0.45 }, Size = { { 0, 0.7, 0.2 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(255, 210, 140), Bright = 5, Speed = { 28, 60 }, Drag = 9, Spread = 90, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -30, 0) },
		},
		BloodSlash = {
			{ Name = "Streak", Tex = "streak", Emit = { 4 }, Life = 0.12, Size = { { 0, 1.8 }, { 1, 0.3 } }, Color = rgb(255, 63, 112), Bright = 2, Speed = { 8, 14 },
				Spread = 30, Orient = "VelocityParallel", Fade = "out" },
			{ Name = "Drops", Tex = "dot", Emit = { 10 }, Life = { 0.3, 0.55 }, Size = { { 0, 0.22, 0.08 }, { 1, 0.05 } }, LE = 0, Color = rgb(90, 0, 18),
				Speed = { 8, 16 }, Drag = 2, Spread = 60, Accel = Vector3.new(0, -45, 0), Fade = "late" },
		},
		BloodSlashBig = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.14, Size = easeOut(4), Fade = "impact", Color = rgb(255, 63, 112), Bright = 1, Z = 1 },
			{ Name = "Streak", Tex = "streak", Emit = { 7 }, Life = 0.16, Size = { { 0, 2.6 }, { 1, 0.3 } }, Color = rgb(255, 63, 112), Bright = 2.5, Speed = { 10, 18 },
				Spread = 50, Orient = "VelocityParallel", Fade = "out" },
			{ Name = "Drops", Tex = "dot", Emit = { 18 }, Life = { 0.35, 0.6 }, Size = { { 0, 0.28, 0.1 }, { 1, 0.05 } }, LE = 0, Color = rgb(90, 0, 18),
				Speed = { 10, 20 }, Drag = 2, Spread = 80, Accel = Vector3.new(0, -45, 0), Fade = "late" },
		},
		-- Blood = false stand-ins (NoBlood): dull iron sparks, short life, nothing red.
		DullSparks = {
			{ Name = "Sparks", Tex = "spark", Emit = { 8 }, Life = { 0.1, 0.2 }, Size = { { 0, 0.4, 0.15 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(205, 208, 214), Bright = 2, Speed = { 10, 22 }, Drag = 9, Spread = 60, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -30, 0) },
		},
		DullSparksBig = {
			{ Name = "Sparks", Tex = "spark", Emit = { 16 }, Life = { 0.12, 0.25 }, Size = { { 0, 0.5, 0.2 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(215, 218, 224), Bright = 2.5, Speed = { 14, 30 }, Drag = 9, Spread = 80, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -30, 0) },
			{ Name = "Streak", Tex = "streak", Emit = { 3 }, Life = 0.1, Size = { { 0, 1.8 }, { 1, 0.3 } }, Color = rgb(200, 204, 212), Bright = 1.2, Speed = { 6, 10 },
				Spread = 40, Orient = "VelocityParallel", Fade = "out" },
		},
		DustPuff = {
			{ Name = "Dust", Tex = "smoke", Emit = { 3 }, Life = { 0.3, 0.5 }, Size = easeOut(1.6), Fade = { { 0, 1 }, { 0.15, 0.7 }, { 1, 1 } }, LE = 0,
				Color = rgb(140, 136, 130), Speed = { 2, 5 }, Drag = 3, Spread = 180 },
		},
		VoidSpark = {
			{ Name = "Sparks", Tex = "spark", Emit = { 8 }, Life = { 0.15, 0.3 }, Size = { { 0, 0.45 }, { 1, 0 } }, Color = rgb(200, 140, 255), Bright = 4,
				Speed = { 14, 28 }, Drag = 8, Spread = 180, Orient = "VelocityParallel", Fade = "late" },
		},
		VoidBurst = {
			{ Name = "Core", Tex = "glow", Emit = { 1 }, Life = 0.2, Size = easeOut(4.5), Fade = "impact", Color = rgb(176, 76, 255), Bright = 1, Z = 1 },
			{ Name = "Ring", Tex = "ring", Emit = { 1 }, Life = 0.3, Size = easeOut(6), Fade = "out", Color = rgb(200, 120, 255), Bright = 1.5 },
			{ Name = "Sparks", Tex = "spark", Emit = { 18 }, Life = { 0.2, 0.4 }, Size = { { 0, 0.5, 0.15 }, { 1, 0 } }, Color = rgb(210, 160, 255), Bright = 4,
				Speed = { 16, 36 }, Drag = 8, Spread = 180, Orient = "VelocityParallel", Fade = "late" },
			{ Name = "Smoke", Tex = "wisp", Emit = { 4, 0.03 }, Life = { 0.5, 0.8 }, Size = easeOut(3), Spin = { -60, 60 }, Fade = { { 0, 1 }, { 0.15, 0.6 }, { 1, 1 } },
				Color = rgb(60, 20, 90), LE = 0.2, Speed = { 2, 4 }, Drag = 3, Spread = 180 },
		},
		NovaBurst = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.25, Size = easeOut(12), Fade = "impact", Color = rgb(176, 76, 255), Bright = 1 },
			{ Name = "Shock", Tex = "ring", Emit = { 1 }, Life = 0.4, Size = easeOut(24), Fade = "late", Color = rgb(210, 150, 255), Bright = 1.5,
				Orient = "VelocityPerpendicular", Speed = 0.001 },
			{ Name = "Sparks", Tex = "spark", Emit = { 40 }, Life = { 0.3, 0.55 }, Size = { { 0, 0.7, 0.2 }, { 1, 0 } }, Color = rgb(210, 160, 255), Bright = 4,
				Speed = { 30, 60 }, Drag = 7, Spread = 180, Orient = "VelocityParallel", Fade = "late" },
			{ Name = "Smoke", Tex = "smoke", Emit = { 10, 0.04 }, Life = { 0.7, 1.1 }, Size = easeOut(5), Spin = { -40, 40 }, Fade = { { 0, 1 }, { 0.15, 0.6 }, { 1, 1 } },
				Color = rgb(50, 16, 80), LE = 0, Speed = { 10, 18 }, Drag = 4, Spread = 180 },
		},
		BlockSparks = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.14, Size = easeOut(4), Fade = "impact", Color = rgb(190, 210, 255), Bright = 1.5, Z = 1 },
			{ Name = "Sparks", Tex = "spark", Emit = { 22 }, Life = { 0.2, 0.4 }, Size = { { 0, 0.6, 0.2 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(220, 232, 255), Bright = 5, Speed = { 25, 50 }, Drag = 9, Spread = 80, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -30, 0) },
		},
		GuardShatter = {
			{ Name = "Ring", Tex = "ring", Emit = { 1 }, Life = 0.3, Size = easeOut(7), Fade = "out", Color = rgb(255, 150, 90), Bright = 1.5 },
			{ Name = "Shards", Tex = "streakDiamond", Emit = { 12 }, Life = { 0.4, 0.65 }, Size = { { 0, 0.5, 0.2 }, { 1, 0 } }, Color = rgb(255, 190, 140), Bright = 2,
				Speed = { 14, 26 }, Drag = 5, Spread = 180, Orient = "VelocityParallel", Accel = Vector3.new(0, -40, 0) },
		},
		BloodSpray = {
			{ Name = "Drops", Tex = "dot", Emit = { 8 }, Life = { 0.3, 0.5 }, Size = { { 0, 0.22, 0.08 }, { 1, 0.05 } }, LE = 0, Color = rgb(110, 0, 20),
				Speed = { 6, 12 }, Drag = 2, Spread = 70, Accel = Vector3.new(0, -45, 0), Fade = "late" },
		},
		Ichor = { -- ghoul: dark bile, no glow
			{ Name = "Drops", Tex = "dot", Emit = { 10 }, Life = { 0.35, 0.6 }, Size = { { 0, 0.26, 0.1 }, { 1, 0.05 } }, LE = 0, Color = rgb(52, 58, 30),
				Speed = { 8, 15 }, Drag = 2, Spread = 70, Accel = Vector3.new(0, -45, 0), Fade = "late" },
		},
		BoneChips = {
			{ Name = "Chips", Tex = "streakDiamond", Emit = { 9 }, Life = { 0.35, 0.6 }, Size = { { 0, 0.3, 0.1 }, { 1, 0 } }, LE = 0, Color = rgb(222, 212, 186),
				Speed = { 10, 20 }, Drag = 3, Spread = 80, Orient = "VelocityParallel", Accel = Vector3.new(0, -45, 0) },
			{ Name = "Dust", Tex = "smoke", Emit = { 3 }, Life = { 0.5, 0.8 }, Size = easeOut(2), Fade = { { 0, 1 }, { 0.15, 0.7 }, { 1, 1 } }, LE = 0,
				Color = rgb(150, 140, 120), Speed = { 2, 4 }, Drag = 3, Spread = 180 },
		},
		GhostWisp = {
			{ Name = "Wisp", Tex = "wisp", Emit = { 5 }, Life = { 0.4, 0.7 }, Size = easeOut(2.4), Spin = { -90, 90 }, Fade = { { 0, 1 }, { 0.2, 0.4 }, { 1, 1 } },
				Color = rgb(150, 90, 255), LE = 0.6, Speed = { 3, 7 }, Drag = 3, Spread = 180 },
		},
		WoodChips = {
			{ Name = "Chips", Tex = "streakDiamond", Emit = { 8 }, Life = { 0.35, 0.6 }, Size = { { 0, 0.3, 0.1 }, { 1, 0 } }, LE = 0, Color = rgb(150, 110, 60),
				Speed = { 10, 18 }, Drag = 3, Spread = 80, Orient = "VelocityParallel", Accel = Vector3.new(0, -45, 0) },
			{ Name = "Straw", Tex = "streak", Emit = { 6 }, Life = { 0.4, 0.7 }, Size = { { 0, 0.5 }, { 1, 0.2 } }, LE = 0, Color = rgb(205, 175, 95),
				Speed = { 6, 12 }, Drag = 3, Spread = 120, Orient = "VelocityParallel", Accel = Vector3.new(0, -25, 0) },
		},
		BoneBurst = {
			{ Name = "Chips", Tex = "streakDiamond", Emit = { 18 }, Life = { 0.5, 0.8 }, Size = { { 0, 0.4, 0.1 }, { 1, 0 } }, LE = 0, Color = rgb(222, 212, 186),
				Speed = { 8, 16 }, Drag = 2, Spread = 180, Orient = "VelocityParallel", Accel = Vector3.new(0, -40, 0) },
		},
		SlamDust = { -- the Bellwarden's clapper hits the floor: a flat dust ring, stone chips, no glow
			{ Name = "Ring", Tex = "ring", Emit = { 1 }, Life = 0.5, Size = easeOut(14), Fade = "out", Color = rgb(120, 112, 128), LE = 0, Bright = 1,
				Orient = "VelocityPerpendicular", Speed = 0.001 },
			{ Name = "Dust", Tex = "smoke", Emit = { 10, 0.03 }, Life = { 0.9, 1.4 }, Size = easeOut(5), Spin = { -40, 40 }, Fade = { { 0, 1 }, { 0.15, 0.55 }, { 1, 1 } },
				Color = rgb(90, 84, 92), LE = 0, Speed = { 8, 16 }, Drag = 4, Spread = 180 },
			{ Name = "Chips", Tex = "streakDiamond", Emit = { 14 }, Life = { 0.45, 0.7 }, Size = { { 0, 0.5, 0.2 }, { 1, 0 } }, LE = 0, Color = rgb(150, 140, 130),
				Speed = { 14, 26 }, Drag = 5, Spread = 70, Orient = "VelocityParallel", Accel = Vector3.new(0, -40, 0) },
		},
		WraithBurst = {
			{ Name = "Wisp", Tex = "wisp", Emit = { 14, 0.05 }, Life = { 0.9, 1.4 }, Size = easeOut(4), Spin = { -90, 90 }, Fade = { { 0, 1 }, { 0.2, 0.35 }, { 1, 1 } },
				Color = rgb(150, 90, 255), LE = 0.6, Speed = { 4, 9 }, Drag = 2, Spread = 180, Accel = Vector3.new(0, 6, 0) },
			{ Name = "Motes", Tex = "dotHalo", Emit = { 24, 0.1 }, Life = { 1, 1.6 }, Size = { { 0, 0.3, 0.1 }, { 1, 0 } }, Color = rgb(190, 140, 255), Bright = 3,
				Speed = { 2, 6 }, Spread = 180, Accel = Vector3.new(0, 4, 0), Fade = "dip" },
		},
	},
}
