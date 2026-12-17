--[[
	VFXConfig — the data side of VFXKit: texture names, flipbook layouts, transparency fades, the
	instant on/off TimeScale, and proven recipes (the kit author's VFX Lab ~5,400-emitter study, distilled in roblox-craft
	references/vfx.md, its drills in <kit>/vfx/examples, and the Steal Treasure effects). A recipe is a list of VFXKit specs; VFXKit.Recipe(parent, "Glint",
	{ Color = ... }) builds every layer with the overrides merged into each.
	Texture traps: the BLACK-background textures (rays, raysSoft, lightningBeam, flareSharp, crescentGlow,
	starfield, energySplash, flameTongue, burstSpikes) MUST run at LE 1 or the black square shows.
	The stock sparkles_main.dds is banned - use `sparkle` / a game texture.
]]
local rgb = Color3.fromRGB

-- The impact ease-out size curve (fast swell, long settle) scaled to a peak of k studs.
local function easeOut(k)
	return { { 0, 0 }, { 0.05, 0.45 * k }, { 0.12, 0.7 * k }, { 0.25, 0.86 * k }, { 0.5, 0.95 * k }, { 1, k } }
end

return {
	-- How long-lived emitters are pushed through their steady state for an instant ON (VFXKit.InstantOn).
	-- NOTE: Roblox clamps ParticleEmitter.TimeScale to 0..1, so this has NO effect (InstantOn = plain enable).
	InstantOnTimeScale = 25,

	Tex = {
		-- workhorses
		spark = "rbxassetid://10439119562", streak = "rbxassetid://6660412891", streakDiamond = "rbxassetid://15431912045",
		needle = "rbxassetid://1315202524", smoke = "rbxassetid://6764385668", wisp = "rbxassetid://10545078665",
		smokeCloud = "rbxassetid://10180479311", glow = "rbxassetid://8451174579", glowRadial = "rbxassetid://1075864321",
		dotHalo = "rbxassetid://8030760338", dot = "rbxassetid://10205180639", sparkle = "rbxassetid://89169149094251",
		ring = "rbxassetid://4609193944", ringHard = "rbxassetid://100035775651006", ringSoft = "rbxassetid://11187763403",
		burstRing = "rbxassetid://10176632695", flare = "rbxassetid://13161986324", star = "rbxassetid://5043599095",
		swirl = "rbxassetid://6706234595", nebula = "rbxassetid://10716752960", vortex = "rbxassetid://10357952493",
		orbShell = "rbxassetid://2916153928", softLine = "rbxassetid://7216979420", beamSmoke = "rbxassetid://7673945506",
		wispBeam = "rbxassetid://6444655780", waveBeam = "rbxassetid://13370272316", jaggedBeam = "rbxassetid://13378758969",
		speedlines = "rbxassetid://6091474388", crescent = "rbxassetid://10558510611", dome = "rbxassetid://242102147",
		veinsBeam = "rbxassetid://10811367080", flareChromatic = "rbxassetid://13948669435",
		-- flipbooks (layouts in Flipbooks below)
		lightningFlip = "rbxassetid://11492870634", lightningFlip2 = "rbxassetid://117907214673915",
		fireFlip = "rbxassetid://11388840312", fireFlip2 = "rbxassetid://11395118687", fireFlip8 = "rbxassetid://11657089737",
		smokeFlip = "rbxassetid://12524470529", smokeFlip2 = "rbxassetid://13712007292", bubbleFlip = "rbxassetid://11373148100",
		-- black background: LE 1 only
		rays = "rbxassetid://11975019541", raysSoft = "rbxassetid://1084999891", lightningBeam = "rbxassetid://5511893461",
		flareSharp = "rbxassetid://11975015979", crescentGlow = "rbxassetid://8101328122", starfield = "rbxassetid://1084976679",
		energySplash = "rbxassetid://13370275515", flameTongue = "rbxassetid://6954174382", burstSpikes = "rbxassetid://8214516794",
		-- the kit author's uploads (Steal Treasure)
		bubble = "rbxassetid://116649285029251", goldStar = "rbxassetid://5946093983", softGlow = "rbxassetid://98411405003052",
		snow = "rbxassetid://136001885840344", petal = "rbxassetid://117480447696162", lightShaft = "rbxassetid://12402898856",
		-- Ride a Monster upload (source vfx/textures/beamGlow.png): a soft band along a BEAM's length (opaque middle row
		-- fading to the edges across its width) for pillars / rings in Stretch mode. "glow" is a tall thin ellipse: on a
		-- beam it only lights a short blob at the middle of the length, so it reads invisible on long beams.
		beamGlow = "rbxassetid://118217825336149",
	},

	-- Texture name -> FlipbookLayout (picked automatically; a spec's Flip overrides).
	Flipbooks = {
		sparkle = "Grid8x8", fireFlip8 = "Grid8x8",
		lightningFlip = "Grid4x4", lightningFlip2 = "Grid4x4", fireFlip = "Grid4x4", fireFlip2 = "Grid4x4",
		smokeFlip = "Grid4x4", smokeFlip2 = "Grid4x4", bubbleFlip = "Grid4x4",
	},

	-- Transparency over life ({ time, value, envelope? }).
	Fades = {
		dip = { { 0, 1 }, { 0.2, 0 }, { 0.75, 0 }, { 1, 1 } }, -- fade in AND out (the most common shape in good packs)
		out = { { 0, 0 }, { 1, 1 } },
		late = { { 0, 0 }, { 0.6, 0 }, { 1, 1 } }, -- hold, then fade
		impact = { { 0, 0 }, { 0.2, 0 }, { 1, 1 } },
		soft = { { 0, 1 }, { 0.3, 0.5 }, { 0.7, 0.5 }, { 1, 1 } },
	},

	-- Proven recipes: lists of VFXKit.Emitter specs. Sizes are studs at the size the effect is
	-- authored at - ScaleTo the model AFTER adding them (ScaleTo scales Size/Speed/Accel, not ZOffset).
	Recipes = {
		-- Soft glow behind an object.
		Glow = {
			{ Name = "Glow", Tex = "glowRadial", Rate = 2, Life = { 1.2, 2 }, Size = { { 0, 3 }, { 1, 3.5 } }, Bright = 1, Fade = "soft", Z = -1 },
		},
		-- Occasional glint on a treasure.
		Glint = {
			{ Name = "Glint", Tex = "flare", Rate = 0.8, Life = { 0.5, 0.8 }, Size = { { 0, 0 }, { 0.5, 1.6 }, { 1, 0 } }, Spin = { -30, 30 }, Bright = 2.8, Z = 0.6, Locked = true },
		},
		-- Twinkling sparkle motes round an item.
		Sparkles = {
			{ Name = "Sparkles", Tex = "sparkle", FlipMode = "Loop", FlipRandom = true, Rate = 20, Life = { 0.8, 1.6 },
				Size = { { 0, 0 }, { 0.5, 1.2, 0.4 }, { 1, 0 } }, Speed = { 0.2, 1.5 }, Spread = 180, Drag = 1.3, Bright = 3.5, Fade = "dip", Locked = true },
		},
		-- Rising motes (magic, heat).
		Motes = {
			{ Name = "Motes", Tex = "dotHalo", Rate = 10, Life = { 1.2, 2.4 }, Size = { { 0, 0.22 }, { 1, 0 } }, Accel = Vector3.new(0, 0.7, 0), Bright = 3, Speed = 0.3, Spread = 180 },
		},
		-- Underwater / potion bubbles.
		Bubbles = {
			{ Name = "Bubbles", Tex = "dotHalo", Rate = 4, Life = { 1.4, 2.2 }, Size = { { 0, 0.2 }, { 1, 0.26 } }, LE = 0.5, Speed = { 0.4, 1.4 }, Accel = Vector3.new(0, 0.6, 0), Rot = 0, Spread = 25 },
		},
		-- Burst of impact sparks (Emit = { count, delay }: Rate 0, fire with VFXKit.Fire).
		ImpactSparks = {
			{ Name = "Sparks", Tex = "spark", Emit = { 24 }, Orient = "VelocityParallel", Squash = 1.8, Life = { 0.25, 0.4 },
				Size = { { 0, 0.4 }, { 1, 0 } }, Speed = { 28, 100 }, Drag = 15, Spread = { 360, 360 }, Bright = 5, Color = rgb(255, 210, 120) },
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.3, Size = { { 0, 2 }, { 1, 4 } }, Fade = "out", Bright = 1, Color = rgb(255, 170, 80) },
		},
		-- Rising embers.
		Embers = {
			{ Name = "Embers", Tex = "spark", Orient = "VelocityParallel", Squash = 1.5, Rate = 8, Life = { 0.8, 1.4 }, Size = { { 0, 0.25 }, { 1, 0 } },
				Speed = { 1.5, 4 }, Spread = 40, Accel = Vector3.new(0, 3.5, 0), Drag = 3, Bright = 5, Color = rgb(255, 140, 40) },
		},
		-- Soft white steam (LE 0.3-0.7; dark smoke = LE 0 and a dark colour).
		Steam = {
			{ Name = "Steam", Tex = "smoke", Rate = 3, Life = { 0.8, 2 }, Size = { { 0, 0.6 }, { 1, 3 } }, LE = 0.5, Speed = { 1, 4 }, Spread = 18, Drag = 1.5, Spin = { -50, 50 }, Fade = "soft", Color = rgb(235, 235, 240) },
		},
		-- Floor rune ring (emit from Top; flat on the floor).
		FloorRing = {
			{ Name = "Ring", Tex = "ringHard", Orient = "VelocityPerpendicular", Speed = 0.001, Rot = 0, Spin = { 15, 30 }, Rate = 1.5, Life = 2,
				Size = { { 0, 1.5 }, { 0.5, 5 }, { 1, 8 } }, Fade = "late", Bright = 2 },
		},
		-- Rarity reveal burst: big flare + dim blur + star twinkles + rising sparkle (fire with VFXKit.Fire).
		Reveal = {
			{ Name = "Flare", Tex = "flare", Emit = { 1 }, Life = 1, Size = { { 0, 0 }, { 0.3, 8 }, { 1, 0 } }, Spin = { 60, 60 }, Bright = 3 },
			{ Name = "Blur", Tex = "glowRadial", Emit = { 1 }, Life = 1.2, Size = { { 0, 20 }, { 1, 30 } }, Fade = "soft", Bright = 1 },
			{ Name = "Twinkles", Tex = "star", Emit = { 12 }, Life = { 0.6, 1.2 }, Size = { { 0, 0 }, { 0.5, 2.5 }, { 1, 0 } }, Speed = { 4, 10 }, Spread = 180, Drag = 4, Bright = 3 },
			{ Name = "Rise", Tex = "sparkle", FlipMode = "Loop", FlipRandom = true, Emit = { 30 }, Life = { 1, 1.6 }, Size = { { 0, 0 }, { 0.4, 1 }, { 1, 0 } },
				Speed = { 2, 6 }, Spread = 180, Accel = Vector3.new(0, 1, 0), Drag = 5, Bright = 4 },
		},
		-- Golden impact burst, ~3 studs (roblox-craft vfx/examples/impact.lua; fire with VFXKit.Fire). Recolour per
		-- layer rather than with one override: the white shards and dark smoke are part of the read.
		Impact = {
			{ Name = "Flash", Tex = "glow", Emit = { 1 }, Life = 0.22, Size = easeOut(7), Fade = "impact", Color = rgb(255, 236, 190), Bright = 3, Z = 2 },
			{ Name = "FlashRing", Tex = "ring", Emit = { 1 }, Life = 0.3, Size = easeOut(10), Fade = "out", Color = rgb(255, 200, 80), Bright = 2, Z = 1 },
			{ Name = "Rays", Tex = "rays", Emit = { 2 }, Life = 0.28, Size = easeOut(11), Fade = "out", Color = rgb(255, 200, 80), Bright = 2, Z = 1 },
			{ Name = "Shockwave", Tex = "ring", Emit = { 1, 0.03 }, Life = 0.45, Size = easeOut(16), Fade = "late", Color = rgb(255, 236, 190),
				Orient = "VelocityPerpendicular", Speed = 0.001, Bright = 2 },
			{ Name = "Sparks", Tex = "spark", Emit = { 40 }, Life = { 0.3, 0.55 }, Size = { { 0, 1.3, 0.4 }, { 1, 0 } }, Squash = { { 0, 1 }, { 1, 0.3 } },
				Color = rgb(255, 200, 80), Bright = 4, Speed = { 30, 75 }, Drag = 10, Spread = 180, Orient = "VelocityParallel", Fade = "late", Accel = Vector3.new(0, -20, 0) },
			{ Name = "Shards", Tex = "streakDiamond", Emit = { 10 }, Life = { 0.45, 0.7 }, Size = { { 0, 0.6, 0.2 }, { 1, 0 } }, Bright = 2,
				Speed = { 14, 26 }, Drag = 5, Spread = 180, Orient = "VelocityParallel", Accel = Vector3.new(0, -40, 0) },
			{ Name = "Sparkles", Tex = "sparkle", Emit = { 18 }, Life = { 0.5, 0.9 }, Size = { { 0, 0.2 }, { 0.3, 0.6, 0.2 }, { 1, 0 } },
				Color = rgb(255, 200, 80), Bright = 5, Speed = { 3, 8 }, Drag = 3, Spread = 180, Fade = "dip" },
			{ Name = "Smoke", Tex = "smoke", Emit = { 7, 0.04 }, Life = { 0.8, 1.2 }, Size = easeOut(4.5), Spin = { -40, 40 }, Fade = { { 0, 1 }, { 0.15, 0.55 }, { 1, 1 } },
				Color = rgb(120, 105, 90), LE = 0, Speed = { 4, 8 }, Drag = 4, Spread = 180 },
		},
		-- Campfire flames, ~2 studs tall, on an attachment at the fuel (vfx/examples/fire.lua). Upright flames keep
		-- Rot +-8..12; add dark smoke (Steam with LE 0, Color ~rgb(46, 40, 40), Size 1 -> 3.4) 2 studs higher.
		Campfire = {
			{ Name = "Flames", Tex = "fireFlip2", Rate = 32, Life = { 0.7, 1 }, Size = { { 0, 1.3, 0.3 }, { 0.35, 2, 0.4 }, { 1, 0.5 } },
				Color = { { 0, rgb(255, 244, 200) }, { 0.25, rgb(255, 190, 60) }, { 0.6, rgb(255, 100, 30) }, { 1, rgb(200, 30, 20) } }, Bright = 1.6,
				Speed = { 3.5, 5 }, Spread = 8, Accel = Vector3.new(0, 4, 0), Rot = { -12, 12 }, Orient = "FacingCameraWorldUp",
				Fade = { { 0, 1 }, { 0.12, 0.1 }, { 0.7, 0.3 }, { 1, 1 } }, Shape = { "Disc", "Volume", "Outward", 0 } },
			{ Name = "Tongues", Tex = "flameTongue", Rate = 16, Life = { 0.45, 0.7 }, Size = { { 0, 0.8 }, { 0.5, 1.7, 0.3 }, { 1, 0.2 } },
				Color = { { 0, rgb(255, 244, 200) }, { 0.25, rgb(255, 190, 60) }, { 0.6, rgb(255, 100, 30) }, { 1, rgb(200, 30, 20) } }, Bright = 2,
				Speed = { 5, 7.5 }, Spread = 10, Rot = { -8, 8 }, Orient = "FacingCameraWorldUp", Fade = "dip", Z = 0.5 },
			{ Name = "Core", Tex = "glow", Rate = 8, Life = 0.5, Size = { { 0, 1.6 }, { 1, 1.1 } }, Color = rgb(255, 150, 50), Bright = 1, Speed = 1.5,
				Fade = { { 0, 1 }, { 0.3, 0.55 }, { 1, 1 } }, Z = 0.3 },
			{ Name = "BaseGlow", Tex = "glowRadial", Rate = 3, Life = 1, Size = 5, Color = rgb(255, 90, 20), Bright = 0.8, Fade = { { 0, 1 }, { 0.5, 0.8 }, { 1, 1 } }, Z = -0.5 },
			{ Name = "Embers", Tex = "dotHalo", Rate = 16, Life = { 1.2, 2 }, Size = { { 0, 0.35, 0.1 }, { 1, 0 } }, Color = { { 0, rgb(255, 220, 120) }, { 1, rgb(255, 70, 20) } },
				Bright = 4, Speed = { 3, 6 }, Spread = 25, Drag = 0.8, Accel = Vector3.new(0.8, 1.5, -0.6), Fade = "late" },
			{ Name = "Sparks", Tex = "spark", Rate = 5, Life = { 0.4, 0.7 }, Size = { { 0, 0.4 }, { 1, 0 } }, Squash = 1.5, Color = rgb(255, 200, 100), Bright = 4,
				Speed = { 7, 11 }, Spread = 15, Drag = 2, Orient = "VelocityParallel" },
		},
		-- Status effect on a character (speed boost, low gravity, haste): build it on EVERY body part (the parts
		-- are the emission volume) and scale Rate by part size (torso ~50, limbs 15-50, head ~10). Override Color
		-- (speed yellow rgb(255, 241, 49), low-gravity violet rgb(140, 0, 255), slow teal rgb(118, 152, 144)).
		LimbStatus = {
			{ Name = "Sparkle", Tex = "sparkle", Rate = 50, Life = { 1, 2 }, Size = { { 0, 0 }, { 1, 0.5, 0.5 } }, Fade = { { 0, 1 }, { 0.2, 0.25 }, { 0.8, 0.23 }, { 1, 1 } },
				Speed = 0.25, Spread = 360, Spin = 10, Z = 0.5, Locked = true },
			{ Name = "Crackle", Tex = "lightningFlip2", Rate = 1, Life = 1, Size = 1.5, Bright = 0.5, Z = 1.5, Locked = true },
		},
		-- Dark contrast specks so sparkles read on pale/bright floors (LE 0, behind).
		Contrast = {
			{ Name = "Contrast", Tex = "star", Rate = 6, Life = { 0.8, 1.4 }, Size = { { 0, 0 }, { 0.5, 0.8 }, { 1, 0 } }, LE = 0, Color = rgb(60, 20, 100), Z = -0.5, Speed = 0.5, Spread = 180 },
		},
	},
}
