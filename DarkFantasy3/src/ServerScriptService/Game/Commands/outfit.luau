return {
	Name = "outfit",
	Description = "Wears a class outfit (AvatarConfig.Outfits): Ironbound, Wizard or Rogue. Kept on respawn.",
	Group = "Game",
	Args = {
		{ Type = "outfit", Name = "class", Description = "Which outfit" },
		{ Type = "players", Name = "players", Description = "Who wears it (default: you)", Optional = true },
	},
}
