--[[
	AttentionConfig — the looks that make a HUD button demand a press (Shared/Modules/Attention). A look is any mix of
	Rays / Wiggle / Pulse / Badge / Ring (see Attention's header). Harvested from +1 Log Rolling's HudConfig.Attention:
	"Offer" was its Starter Pack (always on), "Ready" its Rebirth button (on while a rebirth is affordable).
]]
local RAYS = "rbxassetid://98508264222687" -- soft sunburst (uploaded for +1 Log Rolling: re-upload if it shows blank)

return {
	Bridges = {},
	Looks = {
		-- An always-on offer (starter pack, limited bundle): a slow sunburst + an icon wiggle.
		Offer = {
			Rays = { Image = RAYS, Color = Color3.fromRGB(255, 230, 120), Transparency = 0, Size = 1.6, Period = 6, HideOwn = true,
				Layers = 1 }, -- one layer: two counter-turning layers read as static (2026-10-18)
			Wiggle = { Every = 2.6, Angle = 14, Time = 0.08 },
		},
		-- "You can do this NOW" (rebirth affordable, reward ready): everything, louder.
		Ready = {
			Rays = { Image = RAYS, Color = Color3.fromRGB(255, 240, 200), Transparency = 0.2, Size = 1.9, Period = 5, Layers = 2 },
			Wiggle = { Every = 1.6, Angle = 16, Time = 0.07 },
			Pulse = { Scale = 1.12, Period = 0.5 },
			Badge = true,
			-- the rays alone don't read over a packed grid of colourful buttons: a bright breathing outline does
			Ring = { Color = Color3.fromRGB(255, 236, 120), Thickness = 4, Pad = 5, Radius = 14, Period = 0.5, Dim = 0.6,
				Touch = 0.5 }, -- px sizes x Touch on phones
		},
	},
}
