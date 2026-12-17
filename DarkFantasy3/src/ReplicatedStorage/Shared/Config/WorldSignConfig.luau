--[[
	WorldSignConfig — floating signs over world spots (UiPack WorldSignController, client): a world-sized billboard
	(UiKit WorldLabel: Size in studs, stops growing closer than Near) built from GameUI pack pieces: an icon, the
	pack's 3D gradient title (UiPack "StatText") and a subtitle, bobbing gently. Use it for shop / sell / upgrade
	stands instead of hand-building BillboardGuis.
	  Signs = { { Target, Lift, Title, Gradient, Subtitle, Icon, Kind } }
	    Target    path under workspace of the part / model the sign floats over ("Surface.Stalls.SellStall"),
	              waited for (10 s) so builder output that streams in later still gets its sign
	    Lift      studs above the target's top (its bounding box for a model)
	    Gradient  UiPackConfig.Text kind for the title; Icon = an IconPicksConfig name; Kind = UIConfig.WorldLabels
	  e.g. { Target = "Surface.Stalls.SellStall", Lift = 3, Title = "SELL", Gradient = "Green", Icon = "Cash",
	         Subtitle = "Sell your blocks for cash!", Kind = "Stall" }
	A prop with a painted title (Prop.Title) doesn't need a floating one too: pick one.
]]
return {
	Signs = {},
	Layout = { Icon = 0.62, Title = 0.62, Subtitle = 0.32, Gap = 0.04 }, -- shares of the sign's height / width
	SubtitleColor = Color3.fromRGB(255, 255, 255),
	Stroke = 3, -- px outline on the subtitle
	Bob = { Height = 0.35, Speed = 1.6 }, -- studs, radians per second
}
