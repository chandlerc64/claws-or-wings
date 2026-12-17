--[[
	UiPackConfig — the GameUI pack as the look of EVERY screen (docs/UI_PACK.md). GameUI is the kit author's own
	UI pack, shipped with the kit by permission.
	The pack's real instances live in ReplicatedStorage[Root] (rebuilt from assets/ui/GameUI.json by
	tools/ui_import.lua; the first tools/push.js push installs it); Shared/Modules/UiPack clones them by the
	Templates paths below and recolours them with the Colors palettes (all sampled from the pack itself).

	Colors: { Top, Bottom (face gradient), Lip (the button's own background = the darker base), Outer (ink
	stroke), Shadow (UIShadow glow), Stops (multi-stop gradient instead of Top/Bottom), Rotation }.
	Text: gradients for the top layer of a pack 3D label (UiPack.TextGradient).
	Menus: Source = the pack window cloned for the shell (Main.<Source>), Color = header palette,
	Title, Icon, Tabs = a rarity-style tab column on the right (cloned from Main.Index.Buttons).
]]
local rgb = Color3.fromRGB

local PACK = "rbxassetid://"
local ICONS = {
	Shop = PACK .. "120193355846545", Pass = PACK .. "101290675044650", Rebirth = PACK .. "121755902488154",
	Index = PACK .. "129030873600192", Daily = PACK .. "78232029614793", Upgrades = PACK .. "107595170905450",
	Cash = PACK .. "82091418744362", Clover = PACK .. "129696763827427", Gift = PACK .. "122857906055586",
	Crate = PACK .. "136342823476293", Arrow = PACK .. "126528937891812", Verified = PACK .. "138081334422366",
	LuckyBlock = PACK .. "83377644326374", Check = PACK .. "139529464530005", Clock = PACK .. "78072213686354",
	Backpack = PACK .. "70904786570214", Ticket = PACK .. "130316231507000", Rays = PACK .. "98508264222687",
	Gear = "rbxassetid://103412063811268", -- IconPicksConfig Settings (the pack has no gear)
	Glow = "rbxassetid://98411405003052", -- a soft white round glow on transparency (= VFXConfig.Tex.softGlow), tinted per use
}

return {
	Root = "UiPack", -- ReplicatedStorage child (a ScreenGui holding HUD + Main: components to clone, never a layout)
	Robux = utf8.char(0xE002), -- the Robux glyph the pack prefixes prices with
	Font = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.ExtraBold),
	Ink = rgb(25, 25, 25),

	-- Decorative template art left over from the pack's own buttons/cards (a faint Rebirth / Clover icon behind
	-- the face): UiPack.Get blanks + hides every ImageLabel with one of these names in each clone. Code that wants
	-- a faint background icon sets its Image and Visible itself (window headers, shop cards, HUD squares).
	-- (Steal A Halloween Egg: stray rebirth emblems read as bugs on every non-rebirth button.)
	Leftovers = { "ImageBg" },

	-- Pack pieces by role (paths under Root). UiPack.Get(name) clones one.
	Templates = {
		-- HUD components (UiPack/Widgets). Smallest pieces only: the pack HUD is NOT a layout to fill.
		Window = "Main.Shop",
		TabColumn = "Main.Index.Buttons",
		Tab = "Main.Index.Buttons.Container.Common",
		Badge = "HUD.Left.Daily.Notification",
		WideButton = "HUD.Left.Daily", -- skinned wide button, 3D left label, faint art
		SquareButton = "HUD.Left.Index", -- icon square with a 3D name over its bottom edge
		OfferButton = "HUD.Right.X2Money", -- rainbow offer button with a 3D price under it
		GiftButton = "HUD.Right.StarterPack", -- sunburst rays + art, name over, price under
		CashRow = "HUD.BottomLeft.CashFrame", -- big 3D number + small "+" square
		StatRow = "HUD.BottomLeft.RebirthFrame", -- icon + 3D gradient number
		StatText = "HUD.BottomLeft.RebirthFrame.Amount", -- a bare pack 3D label
		Chip = "HUD.BottomRight.CashBoost", -- icon with a small 3D caption over its bottom
		Bar = "Main.Rebirth.Main.Middle.Bar", -- dark progress bar with a Progress fill
		BigButton = "Main.Rebirth.Main.Bottom.Rebirth.Btn", -- chunky 3D-text button (Rebirth / Skip)
		PriceButton = "Main.Shop.Scrolling.X2Money.Button.Buy", -- green Robux price button
		Pill = "Main.Daily.Main.2.Claim", -- CLAIM / CLAIMED / LOCKED pill
		DayCard = "Main.Daily.Main.2",
		BigDayCard = "Main.Daily.Main.7",
		Cell = "Main.Index.Main.Scrolling.Item",
		Row = "Main.Upgrades.Scrolling.Template",
		Card = {
			Offer = "Main.Shop.Scrolling.ExclusiveOffer", -- rainbow card: art, odds row, two price buttons
			Starter = "Main.Shop.Scrolling.StarterPack", -- art + item frames + VALUE + price w/ old price
			Wide = "Main.Shop.Scrolling.ServerLuck", -- art, x1 -> x2 row, description, price
			Half = "Main.Shop.Scrolling.X2Money", -- half-width: art, title, description, price
			Pack = "Main.Shop.Scrolling.X2Money", -- the Steal Treasure cash tile (ShopCards re-lays the X2Money card out)
		},
	},

	-- The pack's own shine on skinned buttons and headers (Container.Effect stripes, Container.Inner rim): Core.Paint
	-- puts these back for any palette without its own Sheen / Rim, so a repaint (Settings on -> off) never keeps a dull one.
	Sheen = { Color = rgb(255, 255, 255), Transparency = 0.5 },
	Rim = rgb(255, 255, 255),

	Colors = {
		Green = { Top = rgb(255, 255, 0), Bottom = rgb(21, 255, 0), Lip = rgb(7, 138, 0), Outer = rgb(27, 39, 0), Shadow = rgb(170, 255, 127) },
		Red = { Top = rgb(255, 0, 140), Bottom = rgb(255, 0, 4), Lip = rgb(138, 0, 0), Outer = rgb(39, 0, 6), Shadow = rgb(255, 85, 127) },
		Pink = { Top = rgb(255, 114, 199), Bottom = rgb(255, 0, 4), Lip = rgb(121, 3, 7), Outer = rgb(25, 25, 25), Shadow = rgb(255, 85, 127) },
		Orange = { Top = rgb(255, 234, 0), Bottom = rgb(255, 106, 0), Lip = rgb(166, 83, 0), Outer = rgb(39, 34, 0), Shadow = rgb(255, 255, 127) },
		Purple = { Top = rgb(234, 0, 255), Bottom = rgb(106, 0, 255), Lip = rgb(99, 0, 138), Outer = rgb(21, 0, 39), Shadow = rgb(255, 170, 255) },
		Blue = { Top = rgb(144, 235, 253), Bottom = rgb(7, 126, 254), Lip = rgb(0, 71, 138), Outer = rgb(0, 39, 38), Shadow = rgb(170, 255, 255) },
		Gray = { Top = rgb(190, 190, 190), Bottom = rgb(75, 75, 75), Lip = rgb(63, 63, 63), Outer = rgb(25, 25, 25), Shadow = rgb(200, 200, 200) },
		Silver = { Top = rgb(253, 253, 253), Bottom = rgb(136, 136, 136), Lip = rgb(25, 25, 25), Outer = rgb(39, 34, 0), Shadow = rgb(255, 255, 255) },
		Dark = { Top = rgb(138, 138, 138), Bottom = rgb(49, 49, 49), Lip = rgb(25, 25, 25), Outer = rgb(39, 34, 0), Shadow = rgb(255, 255, 255) },
		-- DF3 (dark fantasy, no neon): the kit's Red / Green / Blue are simulator pink, lime and cyan.
		-- Optional per palette: Rim = the face's inner rim colour (default white) and Sheen = the diagonal shine stripes'
		-- { Color, Transparency } (default the pack's white at 0.5, below). Over a dark face the pack's white rim and
		-- stripes read as polished silver (SKILL, run 872), so the dark palettes dull both.
		-- Buttons: STRIKE (oxblood), SKILL and Settings "off" (blackened iron), Settings "on" (iron with an ember rim).
		Blood = { Top = rgb(150, 44, 38), Bottom = rgb(82, 16, 18), Lip = rgb(42, 8, 10), Outer = rgb(14, 4, 6), Shadow = rgb(150, 70, 56),
			Rim = rgb(196, 104, 84), Sheen = { Color = rgb(226, 150, 128), Transparency = 0.82 } },
		Iron = { Top = rgb(74, 72, 80), Bottom = rgb(28, 27, 32), Lip = rgb(14, 13, 16), Outer = rgb(8, 7, 10), Shadow = rgb(96, 92, 104),
			Rim = rgb(118, 114, 124), Sheen = { Color = rgb(150, 146, 158), Transparency = 0.86 } },
		Ember = { Top = rgb(92, 74, 64), Bottom = rgb(36, 28, 28), Lip = rgb(110, 48, 16), Outer = rgb(10, 6, 4), Shadow = rgb(170, 92, 40),
			Rim = rgb(232, 138, 58), Sheen = { Color = rgb(240, 160, 90), Transparency = 0.84 } },
		-- Vitals bars (VitalsConfig): health deep rust, stamina dull amber-bone, mana cold steel. Light enough at the top
		-- to read against the bar's black track on a phone; white value text keeps its black outline.
		Rust = { Top = rgb(184, 64, 44), Bottom = rgb(104, 26, 22), Lip = rgb(48, 10, 8), Outer = rgb(14, 4, 4), Shadow = rgb(150, 70, 56) },
		Amber = { Top = rgb(222, 190, 120), Bottom = rgb(150, 108, 50), Lip = rgb(70, 48, 18), Outer = rgb(20, 14, 6), Shadow = rgb(200, 170, 110) },
		Steel = { Top = rgb(140, 166, 192), Bottom = rgb(56, 80, 112), Lip = rgb(24, 34, 50), Outer = rgb(8, 12, 18), Shadow = rgb(130, 150, 176) },
		Rainbow = { Stops = { rgb(234, 0, 255), rgb(255, 0, 140), rgb(255, 234, 0), rgb(0, 238, 255), rgb(234, 0, 255) }, Rotation = -160,
			Lip = rgb(25, 25, 25), Outer = rgb(39, 34, 0), Shadow = rgb(255, 85, 255) },
	},
	Text = {
		Green = { rgb(255, 255, 0), rgb(21, 255, 0) },
		Pink = { rgb(255, 114, 199), rgb(255, 0, 4) },
		Orange = { rgb(255, 234, 0), rgb(255, 106, 0) },
		Blue = { rgb(144, 235, 253), rgb(7, 126, 254) },
		Purple = { rgb(234, 0, 255), rgb(106, 0, 255) },
		Gold = { rgb(255, 249, 165), rgb(255, 151, 2) },
		White = { rgb(255, 255, 255), rgb(255, 255, 255) },
		Red = { rgb(255, 120, 120), rgb(255, 20, 20) },
		Bone = { rgb(244, 238, 222), rgb(214, 202, 176) }, -- DF3 vitals numbers: bone / off-white over a near-black outline
		Rainbow = { Stops = { rgb(234, 0, 255), rgb(255, 0, 140), rgb(255, 234, 0), rgb(0, 238, 255), rgb(234, 0, 255) }, Rotation = -160 }, -- OfflineController's title
	},

	-- The pack's own art (glossy icons) by meaning; game icons stay in IconPicksConfig.
	Icons = ICONS,
	-- Wide buttons with an Icon: a square icon on the left (Size = share of the button height, X = its left edge) and the
	-- label from Text to Text + Width (shares of the width). nil = the pack look (a huge faded background art that never
	-- reads at HUD size). Race Your Snail 2026-11-04 HUD round vs Grow a Garden + Steal An Egg: rows read as icon + word.
	WideIcon = { Size = 0.86, X = 0.03, Text = 0.27, Width = 0.7 },

	Windows = {
		Order = 10, -- DisplayOrder of the shared "Windows" ScreenGui
		-- Phones: a viewport shorter than CompactHeight px grows every window by Compact (pack windows are
		-- sized in screen fractions, so they would get tiny on an 844x390 landscape phone).
		CompactHeight = 520,
		Compact = 1.1, -- (was 1.32: the Index / Shop felt too big on phones, Preston 2026-10-13 in Steal A Halloween Egg)
		FitMargin = 0.9, -- a window (tabs + header icon included) never takes more than this share of the screen (Window:Fit)
		-- Short (CompactHeight) screens only: this share of the screen height at the BOTTOM stays clear of windows (fit and
		-- centred above it), so a window never crowds the bottom HUD (Dark Fantasy 3's vitals bars sit in the bottom 0.093:
		-- on an 844x390 phone the Gear window's bottom touched them, release playtest run 828, stop 16). 0 = off.
		CompactBottom = 0.1,
		TabWidth = 0.277, -- tab column width as a share of a 1.48-aspect window (the pack's Index)
		TabHeight = 0.133, TabGap = 0.03, -- tab button height / gap (share of the column); many tabs shrink
		Open = { From = 0.65, Time = 0.38, IconFrom = -38, IconTime = 0.55 },
		Close = { To = 0.55, Time = 0.16 },
		-- The window body (the pack's is black at 0.5: busy 3D scenes showed through every row and read as messy,
		-- Find the Rubber Duck 2026-10-30, Preston "too messy"). Rows keep their own lighter fill on top.
		Body = { Color = Color3.fromRGB(24, 26, 44), Transparency = 0 }, -- even 0.08 let a bright scene show through
		-- Dark Fantasy 3 window chrome (Forge, art/ui/window/): an iron header strip and an iron close plate replace the
		-- pack's silver stud header and pink X on every window (UiPack/Window.chrome). nil = the pack look.
		-- Header: 1024 x 118, 9-sliced (Slice keeps the rivet caps, worn top edge and lip at their size on any window
		-- shape; SliceScale follows Top's height). Close: 256 x 256, Pressed on hover / press.
		Chrome = {
			Header = "rbxassetid://95646595760532", Slice = Rect.new(40, 14, 984, 104), Height = 118,
			Close = "rbxassetid://117092301583256", Pressed = "rbxassetid://78600676973996",
		},
	},

	-- Item art (UiPack/Art): ViewportFrame model piles / an icon on the pack's sunburst rays.
	Art = {
		Assets = "Assets", -- model paths are under ReplicatedStorage[Assets]
		TintSkip = "^Face",
		Fov = 30, Pitch = 14,
		Fit = 1.04, Depth = 0.4, -- camera distance: the frame-fit distance x Fit + half the art's depth x Depth (+1 Log Rolling; was 1.25 / 1: pets read tiny)
		Turn = 0.6, Swing = { 28, 1.6 }, -- radians/s; swing degrees, speed
		Bob = { 0.03, 1.6 }, -- share of the art's height, seconds per cycle
		RaysTransparency = 0.35, RaysSpin = 14, -- seconds per turn
	},

	-- Preloading (standing rule: nothing pops in when a window opens). Asset preloading is the Loading system's job
	-- (LoadingConfig stages); here only the view side: an Index view pre-builds its viewports PerFrame cells a frame
	-- (IndexView:Prebuild).
	Preload = { PerFrame = 3 },

	-- RebirthView spec.Tile (+1 Log Rolling): the sunbeams behind a repainted value tile's art: image alpha, size
	-- (x tile height), seconds per turn.
	RebirthTile = { Transparency = 0.55, Size = 2.4, Spin = 16 },

	-- Stud textures in screen UI (UiPack/Studs): every stud SQUARE and one size everywhere = Share x viewport height px
	-- (min Min px), Preston 2026-11-04 "properly square like and never too small". Images: texture -> studs per tile edge
	-- (measured: the pack's card texture is 4 x 4 studs, its button texture 2 x 2).
	Studs = { Share = 0.022, Min = 14, Images = { ["rbxassetid://89333738374139"] = 4, ["rbxassetid://70699239093270"] = 2 } },

	-- Real-money purchase celebration (UiPack/Celebrate). Free claims use Claim below (no confetti).
	Celebrate = {
		Confetti = 70, ConfettiTime = 2.6, Gravity = 900, Speed = { 350, 820 }, Colors = {
			rgb(255, 80, 80), rgb(255, 200, 40), rgb(90, 220, 90), rgb(70, 170, 255), rgb(200, 100, 255), rgb(255, 130, 200),
		},
		-- phones: the size floor (x of the 720px-tall design) and the confetti / flyer count multiplier (+1 Log Rolling
		-- 2026-10-19 mobile scan: the 520px burst filled a phone)
		Touch = { MinScale = 0.5, Count = 0.5 },
		Flyers = 10, FlyerSize = 64, Spread = 150, FlyTime = 0.7, Hold = 0.3, BurstSize = 520, BurstTime = 1,
		SpreadTime = 0.3, -- s the icons take to burst out to their spots (Hold should cover it)
		Stagger = 0.05, -- s between flyers leaving for the target
		Arc = { 180, 180 }, -- px (x the screen scale) the flight path bows up: each flyer picks in this range
	},

	-- A FREE claim's moment on its card (UiPack/ClaimBurst): never confetti (that is for real-money buys only).
	-- Everything is non-interactive and gone by ~1.4 s. Times in s; sizes are shares of the card's longer side.
	-- (Ride a Monster 2026-10-26, Preston: free claims get heavy layered feedback, confetti only on Robux buys.)
	Claim = {
		-- Card punch on its UIScale only (a Size squash would reflow a layout's other cards): grows to Up (UpTime),
		-- squashes down to Dip (DipTime), then springs home (Elastic, Settle). x the card's rest scale.
		Punch = { Up = 1.16, UpTime = 0.09, Dip = 0.93, DipTime = 0.08, Settle = 0.45 },
		-- Glow + two counter-rotating ray layers behind the card in the reward's colour (Icons Glow / Rays).
		Glow = { Size = 2.1, Transparency = 0.15, Grow = 0.18, Time = 0.85 },
		-- Spin = degrees over Time; the inner layer is Inner x the size, Lighten-ed, set Offset degrees off and spins back.
		Rays = { Size = 2.6, Transparency = 0.25, Spin = 140, Grow = 0.22, Time = 0.95, Inner = 0.7, Lighten = 0.4, Offset = 15 },
		-- Shine: a white diagonal band swept across the card face (UIGradient Offset -1 -> 1).
		Shine = { Delay = 0.06, Time = 0.38, Rotation = 25, Width = 0.18, Transparency = 0.35, Z = 95 },
		-- "+amount": a copy of the card's amount label pops (From) at the card centre, grows to Scale, rises and fades.
		Amount = { Scale = 1.6, From = 0.4, Rise = 0.55, Time = 0.9, Fade = 0.35 }, -- Rise = card heights; Fade = last share of Time
		-- The reward icons into their HUD stat (UiPack/Celebrate with these overrides, no flash, no confetti).
		Fly = { Flyers = 6, FlyerSize = 54, Spread = 110, SpreadTime = 0.18, Hold = 0.18, Stagger = 0.07, FlyTime = 0.5, Arc = { 110, 260 } },
		Z = 2, -- the card is lifted this many ZIndex steps over its siblings for the burst
	},

	-- PhoneAspect (optional) = the window's aspect on short (phone) viewports, where width is the spare dimension.
	-- Every menu window: Source = Main.<Source> cloned as the shell; Color = header palette; Extra = the
	-- header button kept (ClaimAll / PremiumPass / Restock; the others are removed); Tabs = a tab column.
	-- Every window's BODY is centred on screen; a tab column hangs off its right (UiPack/Window:Center).
	-- One size family (standing rule): every big window is 0.6 of the screen height like Shop / Index / Daily;
	-- give a Source with another size an explicit Size, never a tiny odd-one-out window.
	Menus = {
		Shop = { Source = "Shop", Color = "Red", Title = "Shop", Icon = ICONS.Shop }, -- one scroll of sections, no side buttons
		-- the one-time offer popup (Shop system, ShopConfig.Ui.OfferMenu): one shop card in a small window
		ShopOffer = { Source = "Shop", Color = "Purple", Title = "Special Offer!", Icon = ICONS.Gift, Size = UDim2.fromScale(0.5, 0.42), Aspect = 2.2 },
		Rewards = { Source = "Daily", Color = "Blue", Title = "Daily Rewards", Icon = ICONS.Daily, Extra = "ClaimAll", Tabs = true }, -- RewardsView retitles it from RewardsUiConfig.Titles ("Playtime Gifts" while RewardsConfig.DailyOn is off)
		Rebirth = { Source = "Rebirth", Color = "Purple", Title = "Rebirth", Icon = ICONS.Rebirth, Size = UDim2.fromScale(0.5, 0.6), Lift = 0.04 }, -- Lift: share of the screen height above centre (+1 Log Rolling)
		-- PackViews a game can use for its own systems (RebirthView / IndexView / UpgradesView):
		Index = { Source = "Index", Color = "Blue", Title = "Index", Icon = ICONS.Index, Tabs = true },
		Upgrades = { Source = "Upgrades", Color = "Green", Title = "Upgrades", Icon = ICONS.Upgrades },
		Settings = { Source = "Upgrades", Color = "Iron", Title = "Settings", Icon = ICONS.Gear }, -- grey header (Preston, both SAHE and Log Rolling)
		Gear = { Source = "Upgrades", Color = "Iron", Title = "Gear", Icon = ICONS.Backpack }, -- Dark Fantasy 3: bag + equip (GearController)
		-- Dark Fantasy 3 village traders (ShopController, ShopConfig.Shops): mode tabs (Buy / Sell / Upgrade / Rest) on the right
		Smith = { Source = "Upgrades", Color = "Iron", Title = "Smith", Icon = ICONS.Upgrades, Tabs = true },
		Apothecary = { Source = "Upgrades", Color = "Iron", Title = "Apothecary", Icon = ICONS.Shop, Tabs = true },
		Inn = { Source = "Upgrades", Color = "Iron", Title = "Inn", Icon = ICONS.Clock, Tabs = true },
		Class = { Source = "Upgrades", Color = "Iron", Title = "Class", Icon = "rbxassetid://113713604650252" }, -- Dark Fantasy 3: class pick (ClassController)
		Results = { Source = "Daily", Color = "Iron", Title = "Crypt Cleared", Icon = ICONS.Gift }, -- Dark Fantasy 3: dungeon results (DungeonController)
	},

	-- HUD guis a purchase / claim celebration flies into, by kind (paths under PlayerGui: the Hud system's
	-- groups, HudConfig: Hud.<Group>.<Name>). Shop cards and reward kinds name these in their Fly. A missing
	-- target = the icons float and fade.
	Targets = {
		Cash = { "Hud", "Stats", "Cash" },
		Gems = { "Hud", "Stats", "Gems" },
	},

	Badge = { Size = 0.3, At = Vector2.new(0.92, 0.06) }, -- the "!" bubble on square buttons / tabs (share, centre)
	Dim = 0.45, -- black overlay on unselected tabs / claimed cards
	Pulse = { 1.07, 0.55 }, -- ready pills / badges: scale, seconds
}
