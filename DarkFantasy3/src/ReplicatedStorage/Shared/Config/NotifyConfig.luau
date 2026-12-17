--[[
	NotifyConfig — the one toast system (NotifyController / NotifyService / Emphasis).
	Look (the kit's house design): big white bold rich text, scaled black stroke, no background (the original Studio
	template adds a soft UIShadow).
	Toasts stack from the TOP of the screen, newest on top, growing in (Back) and shrinking out.
	Style rule: only notify what the screen doesn't already show (no "Equipped X", no countdowns already
	visible). Keep: purchase success / not enough cash, banked items, hands full, rare-find announcements.
]]
local rgb = Color3.fromRGB

return {
	Bridges = { "Notify", "Announcement" }, -- (Net registers them)

	-- Shipped values (Steal A Halloween Egg, 2026-10-11): toasts sit just under the topbar (Top 150 drew them over
	-- window titles), two at a time (two fit above a desktop window's header), 2.2 s each (3 s lingered).
	Duration = 2.2, -- seconds a normal toast stays up
	Max = 2, -- non-sticky toasts on screen at once (the oldest are pushed off)
	Top = 4, -- design px from the screen top (under the topbar) to the first toast
	-- Phones (viewport shorter than UiPackConfig.Windows.CompactHeight): a window fills the height, so while one is
	-- open the stack drops to MenuTop design px, just under the window's header.
	MenuTop = 64,
	MenuMove = 0.2, -- seconds to slide there / back
	-- While a game's objective line shows at the top (ClientState "Objective" = its GuiObject, e.g. DF3's tutorial
	-- STEP line), the stack starts this many design px under the line's bottom edge instead of drawing over it.
	ObjectiveGap = 6,
	Gap = 4, -- design px between toasts
	Grow = 0.35, -- seconds: grow in (Back)
	Shrink = 0.25, -- seconds: shrink out (Back In) + collapse its slot
	Holder = Vector2.new(900, 600), -- design px of the top-centre stack (Fit scales it per device)
	DisplayOrder = 20,

	-- The toast label. Template = path under StarterGui to a hand-designed TextLabel to clone (e.g.
	-- { "Notification", "Template" }, its frame Visible = false: StarterGui keeps the authored copy), drawn at
	-- TemplateScale (a label sized for 1080p: 720 / 1080 maps it onto the 720 px design).
	-- Template = nil builds the same look in code from Label.
	Template = nil,
	TemplateScale = 720 / 1080,
	Label = {
		-- Preston's shipped template: 813 x 104 px at 1080p = 542 x 69 design px ("notifications larger in general",
		-- then "a bit too big now", settled on his own template), GothamSSm Bold.
		Size = Vector2.new(542, 69), -- design px
		Font = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold), -- the UI pack's font
		Color = rgb(255, 255, 255),
		Stroke = 0.06, -- ScaledSize stroke: a fraction of the text size
	},

	-- The big centred banner (NotifyController.Banner): the same label, bigger. Size = design px, Y = share of
	-- screen height of its centre. Motion is the caller's.
	Banner = { Size = Vector2.new(960, 124), Y = 0.5, DisplayOrder = 21 },

	-- Emphasis.Em(word, kind): rich-text colour per kind for the important words.
	Emphasis = {
		Success = rgb(120, 255, 130),
		Warning = rgb(255, 180, 60),
		Error = rgb(255, 95, 95),
		Info = rgb(255, 220, 70),
	},
	-- Sound per kind (SoundConfig names).
	Sounds = { Success = "Pickup", Error = "Error", Info = "Click", Warning = "Click", Announcement = "Announcement" },
	-- The big title over a sticky toast ("TUTORIAL:"): Height = share of a toast's height, Width = of its width.
	Header = { Height = 0.5, Width = 0.3, Color = rgb(255, 220, 70) }, -- (1.1 / 0.7 was too big - playtester)
}
