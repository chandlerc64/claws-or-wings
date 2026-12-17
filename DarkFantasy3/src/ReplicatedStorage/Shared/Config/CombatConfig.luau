--[[
	CombatConfig - the combat core (CombatService on the server, CombatController on the client).

	A character's class is its Outfit attribute (AvatarService: Ironbound / Wizard / Rogue; default Ironbound).
	Each class has its pools (health, stamina, mana), a primary attack (Attack action) and a class ability
	(Ability action):
	  Ironbound  sword, 3-hit chain (third swing heavier, knocks back); Ability = Block (hold): frontal hits lose
	             BlockReduction of their damage and cost stamina instead; an empty stamina bar breaks the guard.
	  Wizard     void bolt, a server-simulated projectile paid in mana; Ability = Nova, a ring blast around you.
	  Rogue      dagger, fast 4-hit chain, x BackstabMultiplier from behind; Ability = Dodge, a dash with i-frames.

	Server authority: the client only says "I pressed Attack / Ability, aiming this way". The server checks the
	cooldown, the cost and that the character is alive, then finds the hits itself from ITS copy of the character
	(boxes in front of the HumanoidRootPart, the bolt stepped with raycasts). Damage targets are Models with a
	Humanoid tagged EnemyTag (the training dummy now, crypt enemies later). Enemies hurt players through
	CombatService.DamagePlayer, which applies block and dodge.

	Character attributes the server keeps (they replicate; the HUD and other systems read them):
	  Class, Stamina, MaxStamina, Mana, MaxMana, Blocking (bool), Guard ("Broken" while guard-broken)
]]
return {
	Bridges = { "CombatAction", "CombatEvent" },

	EnemyTag = "Enemy", -- Models with a Humanoid that player attacks can hurt
	DefaultClass = "Ironbound", -- a character with no Outfit attribute fights as this
	ClassAttribute = "Outfit", -- set by AvatarService on the character
	-- Gear bonuses GearService mirrors on the PLAYER (GearConfig.Attributes): flat max health, flat max mana (classes
	-- with a mana pool only) and a share added to every hit the player lands (0.12 = +12 %).
	Gear = { Health = "GearHealth", Mana = "GearMana", Damage = "GearDamage" },

	-- Pools regenerate after RegenDelay seconds without spending.
	RegenDelay = 0.8,
	StaminaRegen = 28, -- per second
	ManaRegen = 9, -- per second
	Tick = 0.1, -- seconds between regen / state ticks on the server

	-- Aim checks: the client's aim must be a unit vector within MaxAimAngle (degrees) of where the server's
	-- character faces (first person turns the body with the camera; the slack covers latency).
	MaxAimAngle = 100,
	ComboReset = 1.1, -- seconds after a swing before the chain starts over

	-- Player hurt feedback / safety.
	HurtFlash = 0.35, -- seconds the red edge stays on screen

	Classes = {
		Ironbound = {
			Health = 140,
			Stamina = 100,
			Mana = 0,
			Color = Color3.fromRGB(214, 222, 235), -- cold steel slash
			Attack = {
				Kind = "Melee",
				Chain = { 22, 22, 34 }, -- damage per swing in the chain
				Windup = 0.16, -- seconds from press to the hit landing
				Cooldown = 0.62,
				Stamina = 12,
				Range = 7.5, -- studs forward from the root
				Width = 7,
				Height = 9, -- from the feet up: reaches floating enemies
				Knockback = { 0, 0, 38 }, -- per swing, studs/s on unanchored enemies
			},
			Ability = {
				Kind = "Block",
				BlockReduction = 0.8, -- share of a frontal hit the shield stops
				FrontAngle = 110, -- degrees: hits from within this cone of the facing count as frontal
				StaminaPerDamage = 1, -- stamina paid per point of damage stopped
				WalkSpeed = 8, -- while blocking
				GuardBreak = 1.5, -- seconds you can't block after the bar empties
			},
		},
		Wizard = {
			Health = 90,
			Stamina = 80,
			Mana = 100,
			Color = Color3.fromRGB(176, 76, 255), -- violet void
			Attack = {
				Kind = "Bolt",
				Damage = 26,
				Mana = 12,
				Cooldown = 0.55,
				Windup = 0.08,
				Speed = 110, -- studs/s
				Range = 120,
				Radius = 1.2,
				Knockback = 18,
			},
			Ability = {
				Kind = "Nova",
				Damage = 20,
				Mana = 35,
				Cooldown = 6,
				Windup = 0.22,
				Radius = 11,
				Knockback = 55,
			},
		},
		Rogue = {
			Health = 105,
			Stamina = 110,
			Mana = 0,
			Color = Color3.fromRGB(255, 63, 112), -- blood-red edge
			Attack = {
				Kind = "Melee",
				Chain = { 11, 11, 13, 20 },
				Windup = 0.08,
				Cooldown = 0.3,
				Stamina = 7,
				Range = 5.5,
				Width = 5,
				Height = 8.5,
				Knockback = { 0, 0, 0, 22 },
				BackstabMultiplier = 1.5, -- hits landing from behind the target
			},
			Ability = {
				Kind = "Dodge",
				Stamina = 25,
				Cooldown = 0.7,
				Distance = 20, -- studs the dash covers
				Duration = 0.24, -- seconds
				IFrames = 0.35, -- seconds of no damage from the start of the dash
			},
		},
	},

	-- The training dummy (CombatService builds the behaviour; the model lives in Workspace.Training).
	Dummy = {
		Tag = "TrainingDummy",
		Health = 400,
		ResetAfter = 3, -- seconds after it is "broken" (health hits 0) until it stands back up full
		HealAfter = 6, -- seconds without being hit before it heals back to full
		-- It strikes back: after being hit it winds up (glows), then a spinning strike hits every player in Range.
		-- Block it (Ironbound) or dodge through it (Rogue); it comes from the dummy, so a block must face it.
		Counter = { Damage = 14, Range = 9, Windup = 0.9, Cooldown = 2.2 },
		-- Forge's rigged dummy (art/props/combat/TrainingDummy, Base > Torso > Head on Motor6Ds): a faint idle sway,
		-- and a flinch (Torso + Head rock back) on every hit. Uploaded as Chandler 2026-12-17.
		Animations = { idle = 140711749324386, hit = 106872838099662 },
	},

	-- Client feel.
	Feel = {
		NumberRise = 3.2, -- studs a damage number floats up
		NumberTime = 0.8,
		FlashTime = 0.14, -- target hit flash
		Shake = 0.18, -- camera shake strength (degrees) on landing a hit
		HurtShake = 0.6, -- on being hit (sounds and impact bursts: CombatFxConfig)
	},

	-- Bindings for the Input Action System (CombatController builds the InputContext from these).
	Input = {
		Attack = { Keyboard = Enum.KeyCode.MouseLeftButton, Gamepad = Enum.KeyCode.ButtonR2 },
		Ability = { Keyboard = Enum.KeyCode.MouseRightButton, Gamepad = Enum.KeyCode.ButtonL2 },
		AbilityKey = Enum.KeyCode.Q, -- a second keyboard key for the ability (laptops without a right click)
		-- the touch STRIKE / SKILL buttons hide while a ClientState menu window is open (a swing is refused then anyway,
		-- and on a phone they sat beside the Gear / shop windows: release playtest run 828, stop 16)
		HideTouchInMenus = true,
	},
}
