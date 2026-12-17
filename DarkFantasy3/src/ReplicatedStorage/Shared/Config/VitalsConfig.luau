--[[
	VitalsConfig - the health / mana / stamina HUD (VitalsController), bottom centre, built from GameUI pack pieces:
	each vital is an icon + the pack's progress Bar repainted in a pack palette + the value in the pack's 3D stat text.
	Health is the wide bar on the bottom row; mana and stamina share the row above it (a class without mana, e.g.
	Ironbound, shows stamina alone, centred). The potion hotbar (PotionConfig.Hotbar) sits above both.

	The bars live in HudConfig.Groups.Vitals (sized as a share of the screen HEIGHT, so they keep their shape on
	every device). Values come from the character: Humanoid Health / MaxHealth, attributes Mana / MaxMana and
	Stamina / MaxStamina (CombatService writes them). Roblox's own health bar (CoreGui Health) is turned off.

	When a vital drops, a pale "chip" of the lost amount stays on the bar for Chip.Hold s, then slides down to the
	new value (Chip.Time s), so a hit reads at a glance.
]]
return {
	Group = "Vitals", -- HudConfig.Groups entry the bars are built in

	-- Rows, bottom to top. Each bar: Name, Palette (UiPackConfig.Colors), Icon (IconPicksConfig), Value (how to
	-- read it: "Health" = the Humanoid, else the character attribute of that name with Max .. Name as its cap),
	-- Number (show "value / max" on the bar).
	Rows = {
		{ Height = 0.5, Bars = {
			{ Name = "Health", Palette = "Rust", Icon = "VitalHealth", Value = "Health", Number = true },
		} },
		{ Height = 0.34, Bars = {
			{ Name = "Mana", Palette = "Steel", Icon = "VitalMana", Value = "Mana", Number = true },
			{ Name = "Stamina", Palette = "Amber", Icon = "VitalStamina", Value = "Stamina", Number = false },
		} },
	},
	Gap = 0.12, -- share of the group height between rows
	BarGap = 0.03, -- share of the group width between two bars on one row
	IconSize = 1.25, -- icon side as a multiple of its row's height (it overhangs the bar's left end)
	TextShare = 0.82, -- the value text's height as a share of its bar
	-- The value text: the pack stat label ships a pink top gradient on a dark-red base (read magenta on the steel bar,
	-- run 885 shots). Bone top layer (UiPackConfig.Text) over a near-black base and outline, on every bar.
	Text = { Gradient = "Bone", Ink = Color3.fromRGB(20, 16, 20) },

	Chip = { Color = Color3.fromRGB(255, 244, 214), Transparency = 0.25, Hold = 0.35, Time = 0.4 },
	Number = "%d / %d", -- the value text
}
