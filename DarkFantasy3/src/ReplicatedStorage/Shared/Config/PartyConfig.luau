--[[
	PartyConfig - the party panel (PartyController): while you are in a dungeon run with others, the left edge lists
	every other member of your run (players whose attribute DungeonRun matches yours, set by DungeonService) with
	their class icon, name and a pack health bar. A fallen member's bar empties and greys out. Hidden outside a run
	and in a solo run. Lives in HudConfig.Groups.Party (sized by the screen height).
]]
return {
	Group = "Party", -- HudConfig.Groups entry
	RunAttribute = "DungeonRun", -- player attribute DungeonService sets while a player is in a run
	Refresh = 0.2, -- seconds between member / health refreshes (Scheduler.Every)
	Max = 9, -- rows (DungeonConfig.MaxPlayers - 1)
	RowHeight = 0.105, -- share of the group height per member row
	RowGap = 0.012, -- share of the group height between rows
	NameShare = 0.5, -- the name's share of a row's height (the bar takes the rest)
	Header = { Text = "PARTY", Icon = "Party", Height = 0.09 },
	Health = "Red", -- UiPackConfig.Colors palette of the bars
	Fallen = "Gray", -- palette while the member is dead / has no character
	ClassIcons = { Ironbound = "ClassIronbound", Wizard = "ClassWizard", Rogue = "ClassRogue" }, -- IconPicksConfig
}
