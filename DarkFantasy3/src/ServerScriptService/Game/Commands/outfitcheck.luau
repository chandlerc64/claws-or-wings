return {
	Name = "outfitcheck",
	Description = "Admin-only: print every player's outfit and how many outfit pieces are on their character.",
	Group = "Game",
	Args = {
		{ Type = "players", Name = "players", Description = "Who to check (default: every player)", Optional = true },
	},
}
