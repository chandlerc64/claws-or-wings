--[[
	SoundConfig — every sound effect by name (Creator Store audio, picked by title; swap any id freely).
	SoundController plays these; an empty id is silent. Volume = master x each sound's own Volume.
	NotifyController plays Success -> Pickup, Error -> Error, Info/Warning -> Click,
	Announcement -> Announcement; UiKit buttons play Click (Ui.OnClick).
]]
return {
	Volume = 0.6,
	-- ClientState.Settings key (0..1, Settings window): scales these UI sounds AND the Sfx master fader (AudioConfig:
	-- combat, footsteps, ambience). SoundController applies it.
	SettingKey = "SoundVolume",
	Sounds = {
		Click = { Id = "rbxassetid://17779566040", Volume = 0.4 },
		Purchase = { Id = "rbxassetid://134810204798705", Volume = 0.6 }, -- cash register
		Error = { Id = "rbxassetid://115538192371692", Volume = 0.35 },
		Announcement = { Id = "rbxassetid://4612374495", Volume = 0.6 }, -- simple "bling" (a long victory jingle was too much)
		Pickup = { Id = "rbxassetid://4612374393", Volume = 0.6 }, -- bling
		Safe = { Id = "rbxassetid://103516326607012", Volume = 0.6 }, -- achievement bell
		Alert = { Id = "rbxassetid://140672733714900", Volume = 0.9 }, -- "Spotted"
		Hit = { Id = "rbxassetid://112534219704486", Volume = 0.8 }, -- heavy hit
		-- Pro Sound Effects "Bubble Bloop High Pitched Cute 1": item received / placed. Recorded quiet, so boosted.
		Received = { Id = "rbxassetid://9112751536", Volume = 3 },
		Open = { Id = "rbxassetid://116841971399984", Volume = 0.8 }, -- chest opening
		RareOpen = { Id = "rbxassetid://1840076509", Volume = 1 }, -- APM "Through the Roof" sting
		Legendary = { Id = "rbxassetid://77566342592571", Volume = 0.5 }, -- "magical UI" chime (gentle on purpose)
		Mythic = { Id = "rbxassetid://96371406627429", Volume = 0.5 }, -- "Nice Prize"
		Secret = { Id = "rbxassetid://116748378864976", Volume = 0.5 }, -- "magic"
		Unlock = { Id = "rbxassetid://3406813517", Volume = 0.8 }, -- "Power_Up"
		Income = { Id = "rbxassetid://128506762153961", Volume = 0.06 }, -- faint cha-ching (0.18 was too loud)
		Gain = { Id = "rbxassetid://4612374393", Volume = 0.22, Pitch = 1.6 }, -- small repeated gain tick
		Charge = { Id = "rbxassetid://136823772920703", Volume = 0.8 },
		Shake = { Id = "rbxassetid://119461042040425", Volume = 0.35 },
		Splash = { Id = "rbxasset://sounds/impact_water.mp3", Volume = 0.5 },
		Swing = { Id = "rbxasset://sounds/swordslash.wav", Volume = 0.5 },
		Siren = { Id = "rbxassetid://3165700530", Volume = 1 }, -- alarm
		Tick = { Id = "rbxassetid://117751546358455", Volume = 0.9 }, -- countdown beep
		EventStart = { Id = "rbxassetid://1839881844", Volume = 0.9 }, -- APM "Spinning Around (b)": fun 2 s sting
		Thunder = { Id = "rbxassetid://9126099928", Volume = 0.8 },

		-- HatchReveal (+1 Log Rolling, Preston: "make the egg opening sound very addictive"): HatchRevealConfig.Sounds
		EggDrop = { Id = "rbxassetid://9112751536", Volume = 2.2, Pitch = 0.85 }, -- the bubble bloop, lower: eggs land
		EggTick = { Id = "rbxassetid://4612375802", Volume = 0.35 }, -- each shake tick (pitched up per shake)
		EggCrack = { Id = "rbxassetid://9113959343", Volume = 1.2 },
		EggCrack2 = { Id = "rbxassetid://9113959332", Volume = 0.8, Pitch = 1.15 }, -- layered with EggCrack
		RevealCommon = { Id = "rbxassetid://4612374393", Volume = 0.6 },
		RevealUncommon = { Id = "rbxassetid://4612375802", Volume = 0.7 },
		RevealRare = { Id = "rbxassetid://3406813517", Volume = 0.8 },
		RevealEpic = { Id = "rbxassetid://77566342592571", Volume = 0.75 },
		RevealLegendary = { Id = "rbxassetid://1840076509", Volume = 0.9 },
		RevealMythic = { Id = "rbxassetid://96371406627429", Volume = 0.8 },
		RevealSecret = { Id = "rbxassetid://116748378864976", Volume = 0.7 },
		SfxTwinkle = { Id = "rbxassetid://9116418035", Volume = 0.7 }, -- layered on Rare / Epic reveals
		Claim = { Id = "rbxassetid://4612374495", Volume = 0.7, Pitch = 1.1 }, -- Index CLAIM ALL
		EternalSpawn = { Id = "rbxassetid://1839857846", Volume = 0.8 }, -- SpawnAlert
		DivineSpawn = { Id = "rbxassetid://9040193225", Volume = 1 }, -- SpawnAlert (with Thunder)
		LevelUp = { Id = "rbxassetid://77566342592571", Volume = 0.6 }, -- Milestone LevelUp
		RebirthBell = { Id = "rbxassetid://103516326607012", Volume = 0.8 }, -- Rebirth celebration
		YourTurn = { Id = "rbxassetid://9045751375", Volume = 0.8 }, -- Intro title slam
	},
	-- The button audit: every GuiButton in PlayerGui gets the press feel + Click, unless Ui.Feel already hooked it
	-- (attribute FeelAttr) or it sits under a ScreenGui whose name starts with one in Skip (TopbarPlus has its own feel;
	-- Cmdr / Freecam are dev tools).
	Buttons = { FeelAttr = "Feel", Skip = { "Topbar", "Cmdr", "Freecam" } },
	MaxLifetime = 10, -- seconds: a sound that never fires Ended is destroyed after this
}
