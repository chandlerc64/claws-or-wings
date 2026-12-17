--[[
	TutorialService - Dark Fantasy 3's first session (TutorialConfig; from the kit Tutorial system). The game services
	that own each action report it; only the current step moves:
	  TutorialService.Advance(player, stepId)   the step's action happened (ClassService, ShopService, DungeonService:
	                                            the gate takes you; a Kit clear once the run sends you home)
	  TutorialService.Tally(player, stepId)     one more toward a Goal step (CombatService: a dummy hit); advances at Goal
	  TutorialService.Current(player) -> id?    the current step (nil once finished or skipped)
	  TutorialService.Restart(player, id?) -> (ok, why?)   back to the first (or the named) step; refused inside a dungeon
	Saved in data[Config.Field] = { Step, Done, Skipped, Version }: a finished or skipped tutorial never shows again,
	one left part-way resumes at its step on rejoin (a Goal tally starts again from 0). Finishing pays Config.Reward
	gold through InventoryService.AddGold and sends the one Finished toast; skipping pays nothing.
	Client: "Tutorial" { Index, Count, Id, Tally? } or { Done = true } (the text and target come from the shared
	config), resent on "Ready"; "SkipTutorial" {} skips. Player attribute "Tutorial" = the current step id.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.TutorialConfig)
local ClassConfig = require(ReplicatedStorage.Shared.Config.ClassConfig)
local DungeonConfig = require(ReplicatedStorage.Shared.Config.DungeonConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NotifyConfig = require(ReplicatedStorage.Shared.Config.NotifyConfig)
local DataService = require(script.Parent.DataService)
local NotifyService = require(script.Parent.NotifyService)

local TutorialService = {}

local InventoryService -- required in Start: it reaches CombatService, which reports dummy hits here
local tallies: { [Player]: number } = {}

local function stateOf(player: Player)
	local data = DataService.Get(player)
	return data and data[Config.Field]
end

local function indexOf(id: string): number?
	for index, step in Config.Steps do
		if step.Id == id then
			return index
		end
	end
	return nil
end

local function send(player: Player)
	local state = stateOf(player)
	if not state then
		return
	end
	if state.Done then
		player:SetAttribute("Tutorial", nil)
		player:SetAttribute(Config.TallyAttribute, nil)
		Net.Get("Tutorial"):Fire(player, { Done = true })
		return
	end
	local step = Config.Steps[state.Step]
	player:SetAttribute("Tutorial", step.Id)
	player:SetAttribute(Config.TallyAttribute, if step.Goal then tallies[player] or 0 else nil)
	Net.Get("Tutorial"):Fire(player, { Index = state.Step, Count = #Config.Steps, Id = step.Id })
end

local function finish(player: Player, skipped: boolean)
	local state = stateOf(player)
	state.Done, state.Skipped = true, skipped
	tallies[player] = nil
	DataService.Changed(player)
	send(player)
	if not skipped then
		InventoryService.AddGold(player, Config.Reward)
		local color = NotifyConfig.Emphasis.Success
		NotifyService.Send(player, Emphasis.Marked(Config.Toast.Finished:format(Config.Reward), color), "Success")
	end
end

function TutorialService.Current(player: Player): string?
	local state = stateOf(player)
	return if state and not state.Done then Config.Steps[state.Step].Id else nil
end

function TutorialService.Advance(player: Player, id: string)
	local state = stateOf(player)
	if not state or state.Done or Config.Steps[state.Step].Id ~= id then
		return
	end
	tallies[player] = nil
	if state.Step >= #Config.Steps then
		finish(player, false)
		return
	end
	state.Step += 1
	DataService.Changed(player)
	send(player)
end

function TutorialService.Tally(player: Player, id: string)
	local state = stateOf(player)
	local step = state and not state.Done and Config.Steps[state.Step]
	if not step or step.Id ~= id or not step.Goal then
		return
	end
	tallies[player] = (tallies[player] or 0) + 1
	if tallies[player] >= step.Goal then
		TutorialService.Advance(player, id)
	else
		player:SetAttribute(Config.TallyAttribute, tallies[player])
	end
end

function TutorialService.Restart(player: Player, id: string?): (boolean, string?)
	local state = stateOf(player)
	local index = if id then indexOf(id) else 1
	if not state or not index then
		return false, "No tutorial step called " .. tostring(id)
	end
	if player:GetAttribute("DungeonRun") then
		return false, Config.Toast.InRun
	end
	state.Step, state.Done, state.Skipped = index, false, false
	tallies[player] = nil
	DataService.Changed(player)
	send(player)
	return true
end

function TutorialService.Start()
	InventoryService = require(script.Parent.InventoryService)
	DataService.OnPrepare(function(_, data)
		local state = data[Config.Field]
		if state == nil then
			-- a save from before the tutorial existed that already cleared a dungeon: a veteran, no tutorial
			local veteran = Config.SkipIf(data)
			state = { Step = 1, Done = veteran, Skipped = false, Version = Config.Version }
			data[Config.Field] = state
		end
		if not state.Done and state.Version < Config.Version then
			state.Step = 1 -- the steps changed since they started
		end
		state.Version = Config.Version
		state.Step = math.clamp(state.Step, 1, #Config.Steps)
	end)
	DataService.OnLoaded(function(player: Player, data)
		send(player)
		if data[ClassConfig.Field] ~= nil then
			TutorialService.Advance(player, "Class") -- already chose (a returning player part-way through)
		end
		local clears = data[DungeonConfig.Progress.Field]
		if clears and (clears[Config.Kit] or 0) > 0 then
			TutorialService.Advance(player, "Crypt") -- cleared it, then left before the run sent them home
		end
	end)
	Net.Get("Ready"):Connect(function(player: Player)
		send(player)
	end)
	Net.Get("SkipTutorial"):Connect(function(player: Player)
		local state = stateOf(player)
		if state and not state.Done then
			finish(player, true)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		tallies[player] = nil
	end)
end

return TutorialService
