--[[
	LightingConfig - the world's look, one place for every value (LightingService applies it on server start).
	Target (Chandler 2026-12-17, see docs/LIGHTING.md): a blood-red moon in a plum sky with crimson cloud near it,
	violet horizon and mist, violet shadows that never go black, crimson rim light on stone, near-black
	silhouettes, only a few warm practicals.
	The "sun" is the moon: ClockTime + GeographicLatitude aim the key light so it comes from the red moon baked into
	the skybox (above-left of Ravencrest seen from the village). Change them and the moon in the sky no longer
	matches the light: re-run art/map/sky_blood.py with MOON_DIR = Lighting:GetSunDirection() and re-upload.
	Lighting.Technology can't be set by scripts: it must be Future in Properties.
	Colours are 0-255 RGB.
]]
return {
	Lighting = {
		ClockTime = 10.0,
		GeographicLatitude = -24, -- with ClockTime 10: sun direction (0.338, 0.585, -0.737)
		Brightness = 0.9, -- the moon key light
		ColorShift_Top = { 200, 80, 120 }, -- rose-crimson moonlight on lit faces (pure red turned the world red)
		ColorShift_Bottom = { 0, 0, 0 },
		OutdoorAmbient = { 84, 52, 150 }, -- violet sky fill: shadow sides stay readable
		Ambient = { 34, 20, 52 }, -- interiors; the tavern / crypt practicals do the rest
		EnvironmentDiffuseScale = 0.55,
		EnvironmentSpecularScale = 0.6, -- wet stone picks up the crimson sky
		GlobalShadows = true,
		ShadowSoftness = 0.2,
		ExposureCompensation = 0.25,
	},
	Atmosphere = {
		Density = 0.26, -- higher hazes Ravencrest out; it must stay a black silhouette on the moon
		Offset = 0.12,
		Color = { 96, 40, 96 }, -- haze looking toward the moon (red here floods the whole sky)
		Decay = { 60, 35, 130 }, -- haze looking away: violet mist
		Glare = 0.1,
		Haze = 1.6,
	},
	Bloom = { Intensity = 0.8, Size = 28, Threshold = 1.5 },
	ColorCorrection = {
		Name = "DF3_Grade",
		Brightness = 0.0,
		Contrast = 0.04, -- more crushes the plum sky and the violet mountains to black
		Saturation = 0.12,
		TintColor = { 240, 232, 255 },
	},
	Sky = {
		Name = "DF3_NightSky",
		-- art/map/sky_blood.py, 1024 per face, uploaded 2026-12-17 (blood moon v2: plum sky, crimson only near the moon)
		SkyboxFt = "rbxassetid://98149357697613",
		SkyboxBk = "rbxassetid://107581760557694",
		SkyboxLf = "rbxassetid://121805530534683",
		SkyboxRt = "rbxassetid://95044587494612",
		SkyboxUp = "rbxassetid://122035043920796",
		SkyboxDn = "rbxassetid://98575604413291",
		CelestialBodiesShown = false, -- the moon is baked into the faces; no sun disc
		StarCount = 0,
	},
	-- Dungeon grades (client-side, LightingController). While the local player is in a run (player attribute
	-- DungeonKit, set by DungeonService), the keys below are tweened in over the village values above; everything
	-- not listed keeps the village value, and leaving the run (clear, climb out, death, quit) tweens back.
	-- Why: the village grade (plum haze, rose ColorShift, violet tint) was server-wide and turned the dungeons
	-- magenta-pink. Underground the brief is cold stone with violet-black shadows and only the ember practicals warm
	-- (ART_DIRECTION 7b, PUBLISH.md thumbnail briefs). So: blue-grey ambient and haze, a near-neutral cool tint,
	-- a touch less saturation (which mutes the pink without greying the torch light), and a darker, violet Decay
	-- for the recesses. PointLights are not graded by Lighting, so braziers and candles keep their warmth.
	DungeonTween = 1.2, -- seconds
	Dungeons = {
		SunkenCrypt = { -- "cold stone, deep violet-grey shadows, a few ember practicals"
			Lighting = {
				Ambient = { 30, 32, 42 },
				OutdoorAmbient = { 48, 52, 70 },
				ColorShift_Top = { 96, 104, 128 },
				ExposureCompensation = 0.15,
				Brightness = 0.5,
				-- the skybox is plum/crimson: its reflection was most of the pink on crypt stone
				EnvironmentDiffuseScale = 0.12,
				EnvironmentSpecularScale = 0.2,
			},
			Atmosphere = { Color = { 44, 48, 60 }, Decay = { 34, 28, 54 }, Density = 0.32, Haze = 0.8, Glare = 0 },
			ColorCorrection = { TintColor = { 212, 228, 255 }, Saturation = -0.14, Contrast = 0.08 },
		},
		DrownedOssuary = { -- "wet blue-grey stone, violet-black recesses"
			Lighting = {
				Ambient = { 26, 34, 46 },
				OutdoorAmbient = { 40, 54, 72 },
				ColorShift_Top = { 84, 108, 132 },
				ExposureCompensation = 0.1,
				Brightness = 0.5,
				EnvironmentDiffuseScale = 0.12,
				EnvironmentSpecularScale = 0.35, -- a little more sheen: wet stone
			},
			Atmosphere = { Color = { 36, 50, 62 }, Decay = { 30, 26, 50 }, Density = 0.36, Haze = 1.0, Glare = 0 },
			-- stronger than the crypt: the Ossuary stone textures and its braziers read maroon otherwise. Its 11
			-- Light_cold / Light_fill PointLights in Workspace.DrownedOssuary were violet (142,112,255) and are now
			-- cold blue-grey (128,160,210 / 104,120,160), set in the place (run 865).
			ColorCorrection = { TintColor = { 200, 222, 255 }, Saturation = -0.2, Contrast = 0.1, Brightness = 0.03 },
		},
	},
}
