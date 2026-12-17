--[[
	EnemyConfig - crypt enemies (EnemyService on the server, EnemyController on the client).

	Every enemy is a Model with a Humanoid tagged CombatConfig.EnemyTag, so the combat core already lets players
	hurt it; enemies hurt players only through CombatService.DamagePlayer, so block and dodge apply to them.

	AI states: Idle (at its spawn) -> Notice (a player within NoticeRange it can SEE, or anyone who hurts it) ->
	Chase (straight MoveTo with line of sight, PathfindingService around the crypt's colliders without) ->
	Attack (stop, face, telegraph WindupTime, then strike) -> back to Chase. Lose the target (out of LeashRange from
	the spawn, LoseAfter seconds unseen, or it died) -> Return to the spawn and heal.
	Room leash (dungeon runs: EnemyService.Spawn(..., room)): an enemy spawned with a room only notices players inside
	that room (Leash.Margin past its walls), never steps out of it, and stops at the wall when its target leaves. A
	target that stays outside for Leash.GiveUp seconds is dropped and the enemy walks home, keeping its health
	(Leash.Heal). If a player outside hurts it, it may hit back from inside the room for Leash.GiveUp seconds. Death -> EnemyService.Died fires
	(model, type, killer Player?, position) for the loot system (plan item 6), the body breaks and fades.

	Areas: enemies exist only while a player is inside an area's box; they spawn at the area's Spawns (offsets from
	Origin) and respawn RespawnTime after dying, never while a player stands within RespawnClear studs of the spot.
	Nothing ever spawns in the village.

	Bodies: a Model in ServerStorage[BodiesFolder] named like the type: Forge's rigged creatures (forge/town-photoreal
	1176cc3, art/enemies/, built with art/enemies/studio/EnemyRigBuilder.luau). Only if a body is missing does
	EnemyService build a clearly flagged placeholder from Placeholder (Studio parts, named "PLACEHOLDER").

	Animations (published on Chandler's account, art/enemies/roblox_ids.json): idle / walk (by movement) / windup (the
	telegraph) / attack / hit (when hurt, never over a windup) / death (played before the body breaks). Damage lands on
	the attack's Marker (KeyframeMarker), or at MarkerAt seconds into the attack if the marker never arrives.
	The archer's Arrow part shows from the windup's `nock` to the attack's `release`, and the shot leaves from it.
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

	-- Enemies spawned with a room (DungeonService) stay in it; the placed crypt's areas use LeashRange instead.
	Leash = {
		Margin = 1, -- studs past the room's walls that still count as inside (the doorway sill)
		Inset = 1.5, -- studs inside the walls an enemy moves to when its target is at or past the wall
		LungeInset = 3.5, -- a lunge ends this far inside the walls (it slides about 2 studs after the push stops)
		Stray = 4, -- studs outside its room an enemy may be pushed before it turns for home at once
		GiveUp = 3, -- seconds a target may stay outside the room (or a provoker keep shooting in) before it walks home
		Heal = false, -- heal on reaching home after a room give-up (the area leash still heals)
	},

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
			Animations = {
				idle = 96754673837225, walk = 130138868233445, windup = 86585677808539,
				attack = 111145059229122, hit = 140318505304831, death = 91758928680288,
			},
			Marker = "strike", MarkerAt = 0.133, WalkCycleSpeed = 10, DeathTime = 1.6,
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
			Animations = {
				idle = 129848804860439, walk = 95062283945940, windup = 139779917849056,
				attack = 130981854041266, hit = 123480926354725, death = 102471528444819,
			},
			Marker = "release", MarkerAt = 0.067, WalkCycleSpeed = 12, DeathTime = 1.5,
			ArrowPart = "Arrow", -- shown from `nock` to `release`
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
			Animations = {
				idle = 99753005368466, walk = 132150586208087, windup = 133974778110003,
				attack = 132265618686468, hit = 99447177774623, death = 70495295221575,
			},
			Marker = "strike", MarkerAt = 0.133, WalkCycleSpeed = 0, DeathTime = 1.4, -- the float loop keeps its own pace
		},
		-- The dungeon-run boss (DungeonConfig.Boss): a bigger, slower, much tougher ghoul in the Sanctum.
		-- Body = another type's body from BodiesFolder; Scale = Model:ScaleTo (HipHeight below is already scaled).
		CryptGhoulBrute = {
			DisplayName = "The Sexton",
			Body = "CryptGhoul",
			Scale = 1.4,
			Health = 900,
			WalkSpeed = 9,
			HipHeight = 3.08, -- 2.2 * 1.4
			NoticeRange = 60,
			LeashRange = 140,
			Attack = { Kind = "Melee", Range = 8.5, Damage = 34, Windup = 1.0, Cooldown = 2.0, Arc = 160 },
			Placeholder = { Color = Color3.fromRGB(70, 74, 62), Height = 8.6, Width = 3.6, Hunch = 20, Eyes = Color3.fromRGB(200, 60, 60) },
			Animations = {
				idle = 96754673837225, walk = 130138868233445, windup = 86585677808539,
				attack = 111145059229122, hit = 140318505304831, death = 91758928680288,
			},
			Marker = "strike", MarkerAt = 0.133, WalkCycleSpeed = 10, DeathTime = 1.6,
		},
		-- Drowned Ossuary (DungeonConfig.Kits.DrownedOssuary): Forge's Ossuary creatures (forge/town-photoreal c0da918 /
		-- 76f7354, art/enemies/<Name>/, ids in art/enemies/roblox_ids.json), a step up from the crypt.
		-- Slow and hits hardest: a two-hand grab after a long, readable wind-up.
		DrownedThrall = {
			DisplayName = "Drowned Thrall",
			Health = 280,
			WalkSpeed = 7,
			HipHeight = 2.3,
			NoticeRange = 40,
			LeashRange = 90,
			Attack = { Kind = "Melee", Range = 6, Damage = 36, Windup = 1.0, Cooldown = 1.9, Arc = 120 },
			Placeholder = { Color = Color3.fromRGB(60, 72, 70), Height = 6.5, Width = 2.8, Hunch = 12, Eyes = Color3.fromRGB(150, 170, 190) },
			Animations = {
				idle = 72387755504345, walk = 125301789438796, windup = 96192229418792,
				attack = 109231574830407, hit = 79166701506249, death = 105801920027979,
			},
			Marker = "strike", MarkerAt = 0.167, WalkCycleSpeed = 6, DeathTime = 1.6,
		},
		-- Fast, low and frail: skitters in and lunges with a bite.
		OssuaryCrawler = {
			DisplayName = "Ossuary Crawler",
			Health = 95,
			WalkSpeed = 18,
			HipHeight = 0.55, -- low and long (6.8 studs nose to tail)
			NoticeRange = 46,
			LeashRange = 100,
			Attack = { Kind = "Lunge", Range = 12, Damage = 18, Windup = 0.5, Cooldown = 1.5, Lunge = 10, HitRadius = 4.5 },
			Placeholder = { Color = Color3.fromRGB(150, 145, 135), Height = 2.9, Width = 2.4, Hunch = 0, Eyes = Color3.fromRGB(150, 170, 190) },
			Animations = {
				idle = 86214272390275, walk = 136710961080117, windup = 103189900593127,
				attack = 86663842355201, hit = 109370650914984, death = 100917323837487,
			},
			Marker = "strike", MarkerAt = 0.133, WalkCycleSpeed = 18, DeathTime = 1.4,
		},
		-- The one ranged type (still the crypt archer's body).
		DrownedArcher = {
			DisplayName = "Drowned Archer",
			Body = "BoneArcher",
			Health = 110,
			WalkSpeed = 12,
			HipHeight = 2.2,
			NoticeRange = 58,
			LeashRange = 90,
			KeepAway = 14,
			Attack = { Kind = "Arrow", Range = 50, Damage = 22, Windup = 0.85, Cooldown = 2.0, Speed = 105, Radius = 0.6 },
			Placeholder = { Color = Color3.fromRGB(170, 170, 160), Height = 5.8, Width = 1.8, Hunch = 0, Eyes = Color3.fromRGB(140, 200, 255) },
			Animations = {
				idle = 129848804860439, walk = 95062283945940, windup = 139779917849056,
				attack = 130981854041266, hit = 123480926354725, death = 102471528444819,
			},
			Marker = "release", MarkerAt = 0.067, WalkCycleSpeed = 12, DeathTime = 1.5,
			ArrowPart = "Arrow",
		},
		-- The Ossuary boss (DungeonConfig.Kits.DrownedOssuary.Boss), in the fallen-bell arena: an overhead flail slam.
		-- Slam = area damage where the flail's Part (the bell clapper) is at the strike marker (about 5.7 studs in
		-- front, on the floor), not the boss's front arc. Offset (root-relative) is the fallback if the part is missing.
		Bellwarden = {
			DisplayName = "The Bellwarden",
			Health = 1600,
			WalkSpeed = 9,
			HipHeight = 3.7,
			NoticeRange = 64,
			LeashRange = 140,
			Attack = { Kind = "Slam", Range = 8.5, Damage = 48, Windup = 1.2, Cooldown = 2.2, Radius = 6, Part = "Clapper", Offset = Vector3.new(1.2, -3.5, -5.7) },
			Placeholder = { Color = Color3.fromRGB(52, 60, 62), Height = 10.3, Width = 4.4, Hunch = 10, Eyes = Color3.fromRGB(150, 90, 255) },
			Animations = {
				idle = 97137148418878, walk = 85567265085858, windup = 123849987386338,
				attack = 92613118476137, hit = 137388808558905, death = 70467435777039,
			},
			Marker = "strike", MarkerAt = 0.133, WalkCycleSpeed = 9, DeathTime = 1.8,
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
