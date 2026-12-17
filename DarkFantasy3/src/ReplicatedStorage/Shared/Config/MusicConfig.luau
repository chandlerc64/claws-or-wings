--[[
	MusicConfig — background music by mood (MusicController). The mood is picked every Check seconds:
	MusicController.SetOverride(mood) wins; else the first Rule whose player attribute is truthy; else
	Default. Moods crossfade over Fade seconds; a mood with several tracks rotates its playlist (starting
	at a random track), a single track loops. The SettingKey setting (0..1) scales the Music
	SoundGroup. APM Music and DistroKid tracks are licensed for every experience.
	Studio-edited playlists (Steal A Halloween Egg): Sounds in SoundService.<Folder>.<Mood> REPLACE that mood's
	Tracks, so the designer previews them in Studio and deletes the ones they don't like. Tracks is the fallback.
]]
return {
	Volume = 0.35, -- the Music SoundGroup volume
	Fade = 1.6, -- crossfade seconds
	Check = 0.5, -- seconds between mood checks
	SettingKey = "MusicVolume", -- ClientState.Settings key: 0..1, multiplies Volume (Settings window, SettingsConfig)
	Default = "Main",
	Folder = "MusicTracks", -- SoundService.MusicTracks.<Mood>: optional Studio-edited playlists
	-- In priority order: while the player attribute is truthy (or equals Equals when set), that mood plays.
	-- e.g. { Attribute = "World", Equals = 2, Mood = "Halloween" } (+1 Log Rolling's per-world music).
	Rules = {
		-- Event music (Events system): an event with Music = "EclipseMusic" in EventsUiConfig sets that LOCAL player
		-- attribute while it runs. Give it a mood here (and a Moods entry), above the rules it should beat:
		-- { Attribute = "EclipseMusic", Mood = "Eclipse" },
		{ Attribute = "Chased", Mood = "Chase" },
	},

	Moods = {
		-- Dark Fantasy 3 first pass (2026-12-17): night-hamlet set in the vibe of Chandler's "Dark Fantasy TikTok Song" clip
		-- (harp, choir, brooding strings). Preview/replace in SoundService.MusicTracks.<Mood>.
		Main = { -- Hollowmere town at night
			Volume = 1,
			Tracks = {
				"rbxassetid://1842942727", -- APM "Flight Of The Good Witch"
				"rbxassetid://119833986593331", -- DistroKid "Pyralone Harp"
				"rbxassetid://131725496550973", -- APM "Spiritual Rebirth - Underscore 1"
			},
		},
		Calm = { -- tavern / inside
			Volume = 0.9,
			Tracks = {
				"rbxassetid://9048203885", -- APM "Shards Shimmer"
				"rbxassetid://1848113516", -- APM "Choral Hymn To Life"
			},
		},
		Chase = { -- dungeon crawl
			Volume = 1.1,
			Tracks = {
				"rbxassetid://1842292145", -- APM "Behind the Locked Door"
				"rbxassetid://1845241827", -- APM "Tortured Souls"
				"rbxassetid://1843640242", -- APM "Devil's Chant"
			},
		},
	},
}
