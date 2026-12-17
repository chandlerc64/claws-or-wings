return {
	Name = "givegear",
	Aliases = { "gear" },
	Description = "Gives gear (GearItems id, e.g. Longsword_Fine: a GearConfig base + _ + Worn/Common/Fine/Cursed).",
	Group = "Game",
	Args = {
		{ Type = "players", Name = "players", Description = "Who gets it" },
		{ Type = "string", Name = "item", Description = "Item id, e.g. IronHelm_Cursed" },
		{ Type = "integer", Name = "count", Description = "How many", Optional = true },
	},
}
