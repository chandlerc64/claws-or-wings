--[[
	IconPicksConfig — UI icons by name. Path = the source image's relpath, Id = its uploaded asset id (0 = not
	uploaded yet). Until an Id is filled in,
	IconPick.Image(name) shows UIConfig.Icons[Fallback], so the UI never has a hole.
	These ids are uploads on the kit author's user account; a group-owned game re-uploads (same paths) and records.
	Add the game's own picks below the kit's.
]]
return {
	-- Menus / HUD buttons
	Shop = { Path = "General/Shop/Shop Outline 256.png", Id = 89212886922207, Fallback = "CoinStack" },
	Rewards = { Path = "General/Gift Box/Gift Box Outline 256.png", Id = 121205649949590, Fallback = "Chest" },
	Settings = { Path = "General/Settings/Gear Outline 256.png", Id = 103412063811268, Fallback = "Gear" },
	Index = { Path = "Items/Book/Book Outline 256.png", Id = 138602644936204, Fallback = "Book" },
	Rebirth = { Path = "General/Rebirth/Rebirth Outline 256.png", Id = 128206101057387, Fallback = "Upgrade" },
	Upgrade = { Path = "General/Upgrade/Upgrade Outline 256.png", Id = 121084958267146, Fallback = "Upgrade" },
	Stats = { Path = "General/Stats/Stats 2 Outline 256.png", Id = 76451312717668, Fallback = "ArrowUp" },
	-- Currencies / items
	Robux = { Path = "Currency/Robux/Robux Outline 256.png", Id = 112029391178896, Fallback = "CoinStack" },
	Cash = { Path = "Currency/Cash/Cash Outline 256.png", Id = 103513230930752, Fallback = "Cash" },
	CoinStack = { Path = "Currency/Coin Stack/Coin Stack Gold Outline 256.png", Id = 88035916937286, Fallback = "CoinStack" },
	Safe = { Path = "Items/Safe/Safe Outline 256.png", Id = 124474900067972, Fallback = "Chest" },
	Gem = { Path = "Currency/Gem/Gem Blue Outline 256.png", Id = 83276448785838, Fallback = "Sparkle" },
	Chest = { Path = "Items/Chest/Chest 2/Chest Large 2 Outline 256.png", Id = 135868742556746, Fallback = "Chest" },
	LuckyBlock = { Path = "Items/Lucky Block/Lucky Block Yellow Outline 256.png", Id = 116725755671163, Fallback = "QuestionMark" },
	-- Perks / boosts
	Boost = { Path = "General/Lightning Bolt/Lightning Bolt Yellow Outline 256.png", Id = 139552705029339, Fallback = "Lightning" },
	Event = { Path = "General/Lightning Bolt/Lightning Bolt Purple Outline 256.png", Id = 121235309496277, Fallback = "Lightning" },
	Speed = { Path = "Player/Speed/Speed Outline 256.png", Id = 73889871104097, Fallback = "Speed" },
	Rocket = { Path = "Transport/Rocket/Rocket Outline 256.png", Id = 112471393527903, Fallback = "Speed" },
	Magnet = { Path = "Tools/Magnet/Magnet Outline 256.png", Id = 127567686596643, Fallback = "CoinStack" },
	Crown = { Path = "Clothing/Crown/Crown Outline 256.png", Id = 94146179855988, Fallback = "Trophy" },
	Fire = { Path = "Nature/Fire/Fire Outline 256.png", Id = 88365459382455, Fallback = "Star" },
	Plus = { Path = "UI/Plus/Plus Outline 256.png", Id = 79907690083677, Fallback = "Upgrade" },
	-- Rewards / time
	Calendar = { Path = "UI/Calendar/Calendar Outline 256.png", Id = 120302463541527, Fallback = "Star" },
	Timer = { Path = "Tools/Clock/Clock Outline 256.png", Id = 87799752610861, Fallback = "Play" },
	Hourglass = { Path = "Tools/Hourglass/Hourglass Outline 256.png", Id = 83353979972796, Fallback = "Play" },
	GiftBlue = { Path = "General/Gift Box/Gift Box Blue Outline 256.png", Id = 94226587043677, Fallback = "Chest" },
	GiftGreen = { Path = "General/Gift Box/Gift Box Green Outline 256.png", Id = 71747216471688, Fallback = "Chest" },
	GiftPurple = { Path = "General/Gift Box/Gift Box Purple Outline 256.png", Id = 132141787059798, Fallback = "Chest" },
	Lock = { Path = "General/Lock/Lock Outline 256.png", Id = 117069239513475, Fallback = "X" },
	Check = { Path = "UI/Check Mark/Check Mark Outline 256.png", Id = 75816530486817, Fallback = "CheckMark" },
	-- Collection / pets (uploaded on the kit author's user account for Steal A Halloween Egg / +1 Log Rolling)
	Egg = { Path = "Items/Egg/Egg Outline 256.png", Id = 96361145681685, Fallback = "Star" },
	Paw = { Path = "General/Paw/Paw Outline 256.png", Id = 94100211410711, Fallback = "Star" },
	PawWhite = { Path = "General/Paw/Paw Flat White 256.png", Id = 123878010594513, Fallback = "Paw" }, -- tint with ImageColor3
	Moon = { Path = "Nature/Moon/Moon Outline 256.png", Id = 132959437604730, Fallback = "Star" },
	Potion = { Path = "Tools/Potion 1/Potion 1 Purple Outline 256.png", Id = 116984289001710, Fallback = "Star" },
	-- Dark Fantasy 3 potions + the inn's rest (PotionConfig.Potions[].Icon, ShopConfig.Rest.Icon): the pack's Potion 1
	-- recoloured red / blue and a bed drawn in the pack style (art/ui/shop_icons/make_shop_icons.py), uploaded as Chandler
	PotionHealth = { Path = "DF3 art/ui/shop_icons/PotionHealth.png", Id = 125062113484330, Fallback = "Star" },
	PotionMana = { Path = "DF3 art/ui/shop_icons/PotionMana.png", Id = 126355765698224, Fallback = "Star" },
	InnRest = { Path = "DF3 art/ui/shop_icons/InnRest.png", Id = 129585879057908, Fallback = "Star" },
	-- Dark Fantasy 3 gear slots (GearConfig.SlotIcons): drawn in the pack style by art/ui/gear_icons/make_gear_icons.py
	-- (the pack has no helmet/chest/legs icons on the game owner's PC), uploaded as Chandler.
	GearHead = { Path = "DF3 art/ui/gear_icons/GearHead.png", Id = 85407755247744, Fallback = "Star" },
	GearChest = { Path = "DF3 art/ui/gear_icons/GearChest.png", Id = 130204403328486, Fallback = "Star" },
	GearLegs = { Path = "DF3 art/ui/gear_icons/GearLegs.png", Id = 101665483214837, Fallback = "Star" },
	GearWeapon = { Path = "DF3 art/ui/gear_icons/GearWeapon.png", Id = 88590727512257, Fallback = "Star" },
	-- Dark Fantasy 3 HUD (plan item 7): vitals (VitalsConfig), class pick (ClassConfig), party panel, dungeon results.
	-- Icon-pack art, uploaded 2026-12-17 (Rook, plan item 7).
	VitalHealth = { Path = "General/Heart/Heart Outline 256.png", Id = 82719082491491, Fallback = "Star" },
	VitalMana = { Path = "General/Lightning Bolt/Lightning Bolt Outline 256.png", Id = 96232610634406, Fallback = "Star" },
	VitalStamina = { Path = "Player/Run/Run Outline 256.png", Id = 112586927978137, Fallback = "Star" },
	ClassIronbound = { Path = "Weapons/Shield/Shield Silver Outline 256.png", Id = 113713604650252, Fallback = "Star" },
	ClassWizard = { Path = "Weapons/Wizard Staff/Wizard Staff Outline 256.png", Id = 98044796493359, Fallback = "Star" },
	ClassRogue = { Path = "Weapons/Dagger 2/Dagger 2 Bone Outline 256.png", Id = 107293557739241, Fallback = "Star" },
	Party = { Path = "Player/Multiplayer/Multiplayer Outline 256.png", Id = 102035523944851, Fallback = "Star" },
	Skull = { Path = "General/Skull/Skull Outline 256.png", Id = 124300528683043, Fallback = "Star" },
	TrophyOutline = { Path = "General/Trophy/Trophy Outline 256.png", Id = 92719124304779, Fallback = "Trophy" }, -- leaderboard headers
	-- Dark Fantasy 3 Settings window rows (SettingsConfig). Id 0 = not uploaded yet: the row shows the Fallback (the kit's
	-- uploaded eye / music note) until the pack icon is uploaded as the game owner and its Id filled in.
	SettingsCamera = { Path = "DF3 art/ui/settings_icons/SettingsCamera.png", Id = 122018628888739, Fallback = "Eye" }, -- helm-brow eye (Rook, run 875)
	SettingsMusic = { Path = "DF3 art/ui/settings_icons/SettingsMusic.png", Id = 123341186314263, Fallback = "Music" }, -- bell + note (Rook, run 875)
	SettingsSound = { Path = "DF3 art/ui/settings_icons/SettingsSound.png", Id = 95465356800464, Fallback = "Music" }, -- bone speaker
}
