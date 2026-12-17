--[[
	TutorialConfig - Dark Fantasy 3's first session (TutorialService / TutorialController; kit Tutorial system).
	Five steps of the core loop, in the order a new player meets them in the village. Each step is completed by the
	game service that owns the action calling TutorialService.Advance(player, stepId) (or Tally for a counted step):
	  Class   ClassService, a class is picked (a player who already has one skips it on load)
	  Dummy   CombatService, Goal hits on the training dummy
	  Shop    ShopService, the Talk prompt of a keeper in Shops
	  Gate    DungeonService.Enter, the gate takes you (gathering or joining a run)
	  Crypt   DungeonService, a SunkenCrypt run is cleared (data.Dungeons)
	Then Reward gold (InventoryService.AddGold) and the one Finished toast. Progress is saved in data[Field]
	(Step, Done, Skipped, Version); a finished or skipped tutorial never shows again.

	One instruction at a time (taste: a sticky "STEP n / N" line + one pointer, no toast between steps): the objective
	line sits small at the top centre (HUD group "Tutorial", UiPack StatText header + the notification label + a SKIP
	pill), and the GuidePointer (GuidePointerConfig, the dark-fantasy look) points at the step's Target.
	Targets (TutorialController resolves them every frame, client side):
	  { Tag = "x" }                       nearest Model / part with that CollectionService tag
	  { Folder = "x", Names = { ... } }   nearest child of Workspace[Folder] with one of those names
	  { Portal = "x" }                    the Portal-tagged part whose PortalId is x
	  Hide = "DungeonRun"                 no pointer while this player attribute is set (inside a run the crypt itself
	                                      is the target)
	Words in Text between ** ** are painted in Accent (rich text). Goal steps show "%d" = the live tally.
	Version: bump when the steps change; anyone part-way through an older version restarts it.
]]
local SHOPS = { "Smith", "Apothecary" } -- ShopConfig.Shops keys whose Talk prompt completes the Shop step

return {
	Bridges = { "Tutorial", "SkipTutorial" },

	Field = "Tutorial", -- data[Field] = { Step, Done, Skipped, Version }
	Version = 1,
	-- A save from before the tutorial existed that already cleared a dungeon is a veteran: no tutorial for them.
	SkipIf = function(data): boolean
		local clears = data.Dungeons
		return type(clears) == "table" and next(clears) ~= nil
	end,
	Reward = 50, -- gold, on finishing (not on skipping)

	Steps = {
		{ Id = "Class", Text = "Choose your **class**" },
		{ Id = "Dummy", Text = "Strike the training **dummy** %d/3", Goal = 3, Target = "Dummy" },
		{ Id = "Shop", Text = "Talk to the **smith** or the **apothecary**", Target = "Shop" },
		{ Id = "Gate", Text = "Walk through the **dungeon gate**", Target = "Gate" },
		{ Id = "Crypt", Text = "Clear the **Sunken Crypt**: slay its warden", Target = "Gate" },
	},
	Targets = {
		Dummy = { Tag = "TrainingDummy" },
		Shop = { Folder = "ShopKeepers", Names = SHOPS },
		Gate = { Portal = "CryptGate", Hide = "DungeonRun" },
	},
	Shops = SHOPS,
	Kit = "SunkenCrypt", -- DungeonConfig.Kits key whose clear completes the Crypt step
	PortalTag = "Portal", -- PortalConfig.Tag
	TallyAttribute = "TutorialTally", -- player attribute: the current Goal step's count (not saved: a rejoin restarts the count)

	Ui = {
		Group = "Tutorial", -- HudConfig.Groups entry (top centre)
		Header = "STEP %d / %d",
		HeaderGradient = "Gold", -- UiPackConfig.Text kind on the STEP line
		Accent = Color3.fromRGB(235, 170, 95), -- ember: the highlighted words (no cartoon yellow)
		HeaderShare = 0.36, -- share of the group's height the STEP line takes
		-- The SKIP pill: LEFT of the line (on a phone the right end meets the STRIKE button), centred on the group's
		-- height; the STEP line and the step text keep clear of it (each 1 - 2 x Width wide, centred). Height 0.62 = a
		-- ~32 px tap target on a phone (HudConfig.Touch scales the group 1.3).
		Skip = { Text = "SKIP", Confirm = "SKIP?", Palette = "Dark", ConfirmPalette = "Red", Window = 3, Width = 0.15, Height = 0.62 },
		Fade = 0.25, -- seconds the line fades between steps
		-- The line hides while a menu window is open (the window says what to do; the line sat over its title and
		-- under the toasts). NotifyController stacks toasts under the line while it shows ("Objective" event).
		HideInMenus = true,
	},
	Toast = {
		Finished = "Tutorial complete: **+%d gold**",
		InRun = "You can't restart the tutorial inside a dungeon",
	},
}
