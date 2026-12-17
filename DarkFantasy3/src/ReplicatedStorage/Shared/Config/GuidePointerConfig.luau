--[[
	GuidePointerConfig — the look of the guiding arrow (Shared/Modules/GuidePointer, client only). Harvested from
	+1 Log Rolling's 2026-10-18 high-quality pass (Preston: "re-add the tutorial arrow beams but make them look really
	high quality, still with beams and all"): a path of scrolling chevrons over a pulsing soft glow from just ahead of
	the avatar to the floor under the target, a spinning ring with rising rings + sparkles on that spot, and a bouncing
	marker ("HERE" + arrow icon) over the target. Tex names are VFXConfig.Tex names; Fx are VFXConfig recipes.
	Dark Fantasy 3 look (2026-12-17): the same beam pointer (taste: keep our beam pointer), dressed for a night village -
	pale bone chevrons with low light emission, a faint ember glow band and ember ring, rising embers instead of white
	sparkles, a muted ember "HERE". No bright white / cartoon yellow.
]]
local BONE = Color3.fromRGB(226, 212, 186)
local EMBER = Color3.fromRGB(235, 150, 80)

return {
	Bridges = {},
	Arrow = {
		-- White chevron pointing DOWN the image: a beam lays the image's height along its length, top at the avatar's
		-- end, so it points at the target.
		Texture = "rbxassetid://137393225177064", -- DF3 bone chevron (Forge art/ui/guide/chevron.png, uploaded as Chandler 2026-12-17; kit: 125034500555973)
		Width = 4.4, -- studs (3.2 read too thin from the default camera, 2026-10-18)
		Spacing = 3.4, -- studs per arrow (TextureLength)
		Speed = 1.6, -- arrows per second scrolling toward the target
		Colors = { BONE }, -- DF3: pale bone (kit default white)
		FaceCamera = true, -- the chevrons + glow turn to the camera (Preston: "always facing camera"); false lays them flat
		Fade = { { 0, 0.6 }, { 0.05, 0 }, { 0.95, 0 }, { 1, 0.3 } }, -- transparency along the path: a short fade-in at the avatar's end
		LightEmission = 0.4, Bright = 1, -- DF3: low, so the chevrons read as dim bone at night instead of neon (kit 1 / 1.4)
		Glow = { Tex = "glow", Width = 7, Bright = 0.8, Colors = { EMBER }, Fade = { { 0, 0.8 }, { 0.06, 0.3 }, { 0.92, 0.3 }, { 1, 0.7 } },
			Pulse = 0.15, PulseSpeed = 3 }, -- the soft band under the chevrons: width breathes +-Pulse share
		Ring = { Hover = 0.4, Radius = 4, Width = 0.9, Tex = "softLine", Color = EMBER, Bright = 1.4, Fade = { { 0, 0.1 }, { 1, 0.1 } },
			Spin = 1.2 }, -- the ring on the floor under the target (studs, rad / s)
		-- VFXConfig recipes on the ring: { name, overrides }
		Fx = {
			{ "FloorRing", { Color = EMBER, Rate = 0.8, Bright = 1 } },
			{ "Embers", { Rate = 6 } },
		},
		-- studs the path floats over the ground: a floating chevron carpet that clears steps / pads between the player
		-- and the target (2026-10-18: lying on the floor, a path up onto stepped stands ran INSIDE the steps and only a
		-- stub showed)
		Hover = 3,
		Lead = 2.5, -- studs ahead of the avatar (toward the target) the path starts, so the avatar never hides it
		FloorRay = 60, -- studs searched below a target for the floor the path and ring lie on
	},
	-- The bouncing billboard over the target.
	Marker = {
		Text = "HERE",
		Color = EMBER, -- DF3 (kit: bright yellow)
		Size = Vector2.new(170, 130), -- px
		Touch = 0.6, -- size multiplier on phones (2026-10-19 mobile scan: 130 px was a third of a phone screen)
		Lift = 3, Bounce = 1.5, BounceSpeed = 3, -- studs over the target's top, bounce height, speed
		Icons = { Down = "rbxassetid://95486695222842", Up = "rbxassetid://96691534397425" }, -- DF3 greyscale broadheads (Forge art/ui/guide/marker_*.png, Chandler 2026-12-17), tinted Color
	},
}
