--[[
	EnemyConfig - crypt enemies (EnemyService on the server, EnemyController on the client).

	Every enemy is a Model with a Humanoid tagged CombatConfig.EnemyTag, so the combat core already lets players
	hurt it; enemies hurt players only through CombatService.DamagePlayer, so block and dodge apply to them.

	AI states: Idle (at its spawn) -> Notice (a player within NoticeRange it can SEE, or anyone who hurts it) ->
	Chase (straight MoveTo with line of sight, PathfindingService around the crypt's colliders without) ->
	Attack (stop, face, telegraph WindupTime, then strike) -> back to Chase. Lose the target (out of LeashRange from
	the spawn, LoseAfter seconds unseen, or it died) -> Return to the spawn and heal. Death -> EnemyService.Died fires
	(model, type, killer Player?, position) for the loot system (plan item 6), the body breaks and fades.

	Areas: enemies exist only while a player is inside an area's box; they spawn at the area's Spawns (offsets from
	Origin) and respawn RespawnTime after dying, never while a player stands within RespawnClear studs of the spot.
	Nothing ever spawns in the village.

	Bodies: Body = a Model in ServerStorage[BodiesFolder] (Forge's rigged creatures once delivered); until then
	EnemyService builds a clearly flagged placeholder from Placeholder (Studio parts, named "PLACEHOLDER").
]]
return {
	Bridges = { "EnemyEvent" },

	BodiesFolder = "DF3_EnemyBodies", -- ServerStorage folder with one Model per type (named like the type)
	Think = 0.15, -- seconds between AI decisions per enemy
	PathRefresh = 0.9, -- seconds between path recomputes while chasing without line of sight
	PathAgent = { AgentRadius = 2, AgentHeight = 5.5, AgentCanJump = false, WaypointSpacing = 4 },
	EyeHeight = 2, -- studs above the root used for line-of-sight rays
	LoseAfter = 6, -- seconds without seeing the target before giving up
	DespawnAfter = 30, -- seconds an area stays populated after the last player left it
	CorpseTime = 3, -- seconds the broken body stays before it is removed

	Types = {
		-- Slow, hunched, hits very hard: the one you must block or dodge.
		CryptGhoul = {
			DisplayName = "Crypt Ghoul",
			Health = 160,
			WalkSpeed = 10,
			HipHeight = 2.2,
			NoticeRange = 38,
			LeashRange = 90,
			Attack = { Kind = "Melee", Range = 6, Damage = 24, Windup = 0.8, Cooldown = 1.8, Arc = 140 },
			Placeholder = { Color = Color3.fromRGB(86, 92, 78), Height = 6.2, Width = 2.6, Hunch = 18, Eyes = Color3.fromRGB(190, 170, 90) },
		},
		-- Keeps its distance and shoots; weak up close.
		BoneArcher = {
			DisplayName = "Bone Archer",
			Health = 70,
			WalkSpeed = 12,
			HipHeight = 2.2,
			NoticeRange = 55,
			LeashRange = 90,
			KeepAway = 14, -- backs off when a player is closer than this
			Attack = {
				Kind = "Arrow",
				Range = 48,
				Damage = 16,
				Windup = 0.9, -- the draw
				Cooldown = 2.2,
				Speed = 95,
				Radius = 0.6,
			},
			Placeholder = { Color = Color3.fromRGB(196, 188, 168), Height = 5.8, Width = 1.8, Hunch = 0, Eyes = Color3.fromRGB(140, 200, 255) },
		},
		-- Fast and frail: drifts in and lunges.
		CryptWraith = {
			DisplayName = "Crypt Wraith",
			Health = 55,
			WalkSpeed = 20,
			HipHeight = 3.2, -- floats
			NoticeRange = 45,
			LeashRange = 100,
			Attack = { Kind = "Lunge", Range = 11, Damage = 12, Windup = 0.45, Cooldown = 1.6, Lunge = 12, HitRadius = 4.5 },
			Placeholder = { Color = Color3.fromRGB(24, 18, 34), Height = 6.6, Width = 2.2, Hunch = 6, Eyes = Color3.fromRGB(150, 90, 255) },
		},
	},

	Areas = {
		SunkenCrypt = {
			Origin = Vector3.new(400, -200, 800), -- crypt-local (0,0,0); floor top is local y 0
			-- Box (local, min / max) a player must be inside for the area to be populated.
			Min = Vector3.new(-20, -10, -150),
			Max = Vector3.new(40, 30, 10),
			RespawnTime = 45,
			RespawnClear = 40,
			Spawns = {
				{ Type = "CryptGhoul", At = Vector3.new(8, 0, -52) }, -- first gallery
				{ Type = "CryptWraith", At = Vector3.new(20, 0, -40) }, -- the side alcove (off the pedestal at x 28)
				{ Type = "BoneArcher", At = Vector3.new(8, 0, -90) }, -- end of the gallery, shooting up it
				{ Type = "CryptGhoul", At = Vector3.new(0, 0, -118) }, -- sanctum
				{ Type = "CryptWraith", At = Vector3.new(20, 0, -126) },
				{ Type = "BoneArcher", At = Vector3.new(8, 0, -140) }, -- sanctum back wall
			},
		},
	},
}
