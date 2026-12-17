--[[
	TutorialController - shows Dark Fantasy 3's current tutorial step (TutorialService decides it: "Tutorial"
	{ Index, Count, Id } or { Done = true }).
	  The objective: one line at the top centre (HUD group TutorialConfig.Ui.Group): a pack "STEP n / N" header, the
	  step's text in the notification look (its **marked** words in the ember Accent, a Goal step's live count from the
	  TallyAttribute), and a SKIP pill on its left that asks once more ("SKIP?") before it fires SkipTutorial.
	  The pointer: the GuidePointer (GuidePointerConfig) to the step's Target (TutorialConfig.Targets), resolved every
	  frame because keepers, the dummy and the gate stream in; hidden while the target's Hide attribute is set (inside a
	  dungeon run) and while you stand on it.
	Nothing shows until the server sends a step, and nothing once the tutorial is done or skipped. The line hides while a
	menu window is open (Ui.HideInMenus); every change emits ClientState "Objective" (the group, or nil when hidden) so
	NotifyController stacks toasts under it instead of over it.
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config.TutorialConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local GuidePointer = require(ReplicatedStorage.Shared.Modules.GuidePointer)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local HudController = require(script.Parent.HudController)
local ClientState = require(script.Parent.Parent.State.ClientState)

local TutorialController = {}

local player = Players.LocalPlayer
local U = Config.Ui
local group: Frame, header: TextLabel, line: TextLabel, skip: GuiObject
local pointer
local current = nil -- the TutorialConfig step on screen
local index, count = 0, 0
local confirmUntil = 0

local function partOf(instance: Instance): BasePart?
	if instance:IsA("BasePart") then
		return instance
	end
	return if instance:IsA("Model") then instance.PrimaryPart else nil
end

-- The nearest of a list of candidates to the avatar.
local function nearest(candidates: { Instance }): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local best, bestD = nil, math.huge
	for _, candidate in candidates do
		local part = partOf(candidate)
		if part and part:IsDescendantOf(workspace) then
			local d = if root then (part.Position - root.Position).Magnitude else 0
			if d < bestD then
				best, bestD = part, d
			end
		end
	end
	return best
end

local function resolve(name: string?): BasePart?
	local target = name and Config.Targets[name]
	if not target or (target.Hide and player:GetAttribute(target.Hide)) then
		return nil
	end
	if target.Tag then
		return nearest(CollectionService:GetTagged(target.Tag))
	elseif target.Folder then
		local folder = workspace:FindFirstChild(target.Folder)
		local list = {}
		for _, childName in (if folder then target.Names else {}) do
			table.insert(list, folder:FindFirstChild(childName))
		end
		return nearest(list)
	end
	local list = {}
	for _, part in CollectionService:GetTagged(Config.PortalTag) do
		if part:GetAttribute("PortalId") == target.Portal then
			table.insert(list, part)
		end
	end
	return nearest(list)
end

local function stepText(): string
	local text = current.Text
	if current.Goal then
		text = text:format(math.min(player:GetAttribute(Config.TallyAttribute) or 0, current.Goal))
	end
	return Emphasis.Marked(text, U.Accent)
end

local function paintSkip(confirm: boolean)
	UiPack.SetPill(skip, if confirm then U.Skip.ConfirmPalette else U.Skip.Palette, if confirm then U.Skip.Confirm else U.Skip.Text)
end

local function onSkip()
	local now = os.clock()
	if now < confirmUntil then
		confirmUntil = 0
		Net.Get("SkipTutorial"):Fire({})
		return
	end
	confirmUntil = now + U.Skip.Window
	paintSkip(true)
	task.delay(U.Skip.Window, function()
		if os.clock() >= confirmUntil and skip.Parent then
			paintSkip(false)
		end
	end)
end

local function build()
	group = HudController.Group(U.Group)
	group.Visible = false
	header = UiPack.Get("StatText")
	header.Name, header.AnchorPoint, header.ZIndex = "Step", Vector2.new(0.5, 0), 5
	header.Position, header.Size = UDim2.fromScale(0.5, 0), UDim2.fromScale(1 - 2 * U.Skip.Width, U.HeaderShare)
	UiPack.TextGradient(header, U.HeaderGradient)
	header.Parent = group
	line = Ui.Label({ Name = "Objective", RichText = true, Title = true, AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, U.HeaderShare), Size = UDim2.fromScale(1 - 2 * U.Skip.Width, 1 - U.HeaderShare), ZIndex = 5, Parent = group })
	skip = UiPack.Pill(U.Skip.Palette, U.Skip.Text, onSkip, { Name = "Skip", AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5), Size = UDim2.fromScale(U.Skip.Width, U.Skip.Height), Parent = group })
	pointer = GuidePointer.new("Tutorial")
end

-- Shown when there is a step and (Ui.HideInMenus) no menu window is open; tells NotifyController where it is.
local function refresh()
	local visible = current ~= nil and not (U.HideInMenus and ClientState.MenuOpen() ~= nil)
	if group.Visible ~= visible then
		group.Visible = visible
		ClientState.Emit("Objective", if visible then group else nil)
	end
end

local function show(step)
	local fresh = current ~= step
	current = step
	refresh()
	if not step then
		pointer:Update(nil)
		return
	end
	UiPack.Text(header, U.Header:format(index, count))
	line.Text = stepText()
	if fresh then
		confirmUntil = 0
		paintSkip(false)
		local stroke = line:FindFirstChildOfClass("UIStroke")
		line.TextTransparency, stroke.Transparency = 1, 1
		TweenService:Create(line, TweenInfo.new(U.Fade), { TextTransparency = 0 }):Play()
		TweenService:Create(stroke, TweenInfo.new(U.Fade), { Transparency = 0 }):Play()
	end
end

local function onStep(payload)
	if payload.Done then
		show(nil)
		return
	end
	index, count = payload.Index, payload.Count
	show(Config.Steps[payload.Index])
end

-- The current step's Id (nil when there is none), for controllers that react to it.
function TutorialController.Current(): string?
	return current and current.Id
end

function TutorialController.Start()
	Net.Get("Tutorial"):Connect(onStep) -- (before anything that yields: the Ready resend must find it)
	build()
	ClientState.On("Menu", refresh)
	player:GetAttributeChangedSignal(Config.TallyAttribute):Connect(function()
		if current and current.Goal then
			line.Text = stepText()
		end
	end)
	Scheduler.Bind("Tutorial", "Frame", function()
		pointer:Update(if current then resolve(current.Target) else nil)
	end)
end

return TutorialController
