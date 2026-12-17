--[[
	LanternConfig - warm flame flicker on the village lanterns and the crypt torches (LanternController, client only).
	Every warm Light (PointLight / SpotLight / SurfaceLight) under Roots gets its Brightness driven by smooth noise:
	base * (1 - Depth * noise), plus a short dip now and then (a gust in the flame). Cold lights (moonlight, magic)
	are left alone: "warm" = red is the strongest channel, blue the weakest, and red beats blue by WarmGap (0-255).
	Lights farther than Range from the camera hold still at their base brightness.
]]
return {
	Roots = { "Town", "SunkenCrypt", "DungeonRuns" }, -- workspace children holding lanterns and torches
	WarmGap = 60,
	Skip = "EnemyType", -- lights inside a model with this attribute (enemy glows) never flicker
	Range = 160, -- studs from the camera
	Depth = 0.28, -- how far the noise pulls Brightness down (0.28 = between 72% and 100% of base)
	Speed = 7, -- noise speed (higher = a faster, more nervous flame)
	Dip = { Chance = 0.04, Depth = 0.35, Time = 0.18 }, -- per light per second; extra drop; seconds
	Tier = "Gui", -- Scheduler tier (30 Hz render)
}
