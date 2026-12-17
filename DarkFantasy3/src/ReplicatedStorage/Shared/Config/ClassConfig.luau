--[[
	ClassConfig - the class pick (ClassService + ClassController). A player picks Ironbound, Wizard or Rogue in the
	"Class" window (UiPack Upgrades view, one row per class: its icon, its stats from CombatConfig.Classes and a
	Choose button). The pick is SAVED (profile field Class) and worn on every spawn through AvatarService.SetOutfit,
	which sets the character's class attribute that combat, weapons and gear follow.

	The window opens by itself on a player's first join (no Class saved yet) and from its topbar icon
	(TopbarConfig). Changing class is refused inside a dungeon run (player attribute DungeonRun).
]]
return {
	-- ClassPick C->S { Class }
	Bridges = { "ClassPick" },

	Menu = "Class", -- UiPackConfig.Menus entry
	Field = "Class", -- saved profile field (nil until the first pick; snapshot to ClientState.Data)
	AskFirst = 1.5, -- seconds after the save loads before the window opens on a first join

	-- Window rows, top to bottom: the class key (CombatConfig.Classes / AvatarConfig.Outfits), its icon
	-- (IconPicksConfig) and one line on how it plays.
	Classes = {
		{ Key = "Ironbound", Icon = "ClassIronbound", Blurb = "Sword and shield. Blocks hits." },
		{ Key = "Wizard", Icon = "ClassWizard", Blurb = "Bolts and a nova. Fragile." },
		{ Key = "Rogue", Icon = "ClassRogue", Blurb = "Quick daggers and a dash." },
	},
	Stats = { Health = "%d HP", Mana = "%d Mana", Stamina = "%d Stamina" }, -- the row's stat line, in this order; a 0 stat is left out
	StatOrder = { "Health", "Mana", "Stamina" },
	StatGap = "   ",
	Title = "Choose your class",
	Button = {
		Pick = { Text = "Choose", Color = "Green" },
		Current = { Text = "Current", Color = "Gray" },
	},

	Toast = {
		Picked = "You are now %s", -- class name (emphasised)
		InRun = "Change class in the village.",
	},
}
