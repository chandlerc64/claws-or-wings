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
}
