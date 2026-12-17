--[[
	DoorService - every Model tagged DoorConfig.Tag becomes a door players open and close with a ProximityPrompt.
	The leaf swings about its hinge (HingeOffset from the PrimaryPart, closed pose) by OpenYaw degrees.
	Server-owned and anchored, so every player sees the same state. Setup: DoorConfig.
]]
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local DoorConfig = require(ReplicatedStorage.Shared.Config.DoorConfig)

local DoorService = {}

local doors = {} -- [Model] = state

local function setAngle(state, alpha)
	local hinge = state.Hinge
	local turn = hinge * CFrame.Angles(0, math.rad(state.OpenYaw) * alpha, 0) * hinge:Inverse()
	state.Model:PivotTo(turn * state.ClosedPivot)
end

local function swing(state, open)
	state.Open = open
	state.Prompt.ActionText = open and DoorConfig.CloseText or DoorConfig.OpenText
	if state.Tween then
		state.Tween:Cancel()
	end
	local value = state.Alpha
	local tween = TweenService:Create(
		value,
		TweenInfo.new(DoorConfig.SwingTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ Value = open and 1 or 0 }
	)
	state.Tween = tween
	tween:Play()
	if open and DoorConfig.AutoCloseAfter > 0 then
		local token = {}
		state.CloseToken = token
		task.delay(DoorConfig.AutoCloseAfter, function()
			if state.CloseToken == token and state.Open then
				swing(state, false)
			end
		end)
	end
end

local function addDoor(model)
	if doors[model] or not model:IsA("Model") then
		return
	end
	local primary = model.PrimaryPart
	local offset = model:GetAttribute("HingeOffset")
	if not primary or typeof(offset) ~= "Vector3" then
		warn(`[DoorService] {model:GetFullName()} needs a PrimaryPart and a Vector3 HingeOffset attribute`)
		return
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			part.CanCollide = true
		end
	end
	local hingePos = primary.CFrame:PointToWorldSpace(offset)
	local alpha = Instance.new("NumberValue")
	alpha.Name = "SwingAlpha"
	local prompt = Instance.new("ProximityPrompt")
	prompt.ObjectText = DoorConfig.ObjectText
	prompt.MaxActivationDistance = DoorConfig.PromptDistance
	prompt.HoldDuration = DoorConfig.PromptHoldTime
	prompt.RequiresLineOfSight = false
	prompt.Parent = primary
	local state = {
		Model = model,
		Hinge = CFrame.new(hingePos),
		ClosedPivot = model:GetPivot(),
		OpenYaw = model:GetAttribute("OpenYaw") or 90,
		Alpha = alpha,
		Prompt = prompt,
		Open = false,
	}
	alpha.Parent = model
	alpha.Changed:Connect(function(v)
		setAngle(state, v)
	end)
	prompt.Triggered:Connect(function()
		swing(state, not state.Open)
	end)
	doors[model] = state
	local startOpen = model:GetAttribute("StartOpen") == true
	alpha.Value = startOpen and 1 or 0
	setAngle(state, alpha.Value)
	state.Open = startOpen
	prompt.ActionText = startOpen and DoorConfig.CloseText or DoorConfig.OpenText
end

local function removeDoor(model)
	local state = doors[model]
	if not state then
		return
	end
	if state.Tween then
		state.Tween:Cancel()
	end
	state.Prompt:Destroy()
	state.Alpha:Destroy()
	doors[model] = nil
end

function DoorService.Start()
	if not RunService:IsServer() then
		return
	end
	CollectionService:GetInstanceAddedSignal(DoorConfig.Tag):Connect(addDoor)
	CollectionService:GetInstanceRemovedSignal(DoorConfig.Tag):Connect(removeDoor)
	for _, model in CollectionService:GetTagged(DoorConfig.Tag) do
		addDoor(model)
	end
end

return DoorService
