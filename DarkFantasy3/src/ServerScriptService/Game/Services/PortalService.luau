--[[
	PortalService - every BasePart tagged PortalConfig.Tag gets a ProximityPrompt that moves the player to the
	portal whose PortalId matches its Target attribute (same server, no TeleportService). Setup: PortalConfig.
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PortalConfig = require(ReplicatedStorage.Shared.Config.PortalConfig)

local PortalService = {}

local byId = {} -- [PortalId] = BasePart
local lastUse = {} -- [Player] = os.clock()

function PortalService.Find(id: string): BasePart?
	local part = byId[id]
	if part and part.Parent then
		return part
	end
	for _, p in CollectionService:GetTagged(PortalConfig.Tag) do
		if p:GetAttribute("PortalId") == id then
			byId[id] = p
			return p
		end
	end
	return nil
end

-- Where a character lands at a portal: on its top face, ArriveOffset in front, facing out.
function PortalService.ArrivalCFrame(part: BasePart): CFrame
	local look = part.CFrame.LookVector * Vector3.new(1, 0, 1)
	look = if look.Magnitude > 0.01 then look.Unit else Vector3.new(0, 0, -1)
	local top = part.Position + Vector3.new(0, part.Size.Y / 2, 0) + look * PortalConfig.ArriveOffset
	return CFrame.lookAt(top, top + look)
end

function PortalService.Send(player: Player, targetId: string): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (humanoid and root and humanoid.Health > 0) then
		return false
	end
	local target = PortalService.Find(targetId)
	if not target then
		warn(`[PortalService] no portal with PortalId "{targetId}"`)
		return false
	end
	local now = os.clock()
	if lastUse[player] and now - lastUse[player] < PortalConfig.Cooldown then
		return false
	end
	lastUse[player] = now
	local stand = humanoid.HipHeight + root.Size.Y / 2
	character:PivotTo(PortalService.ArrivalCFrame(target) + Vector3.new(0, stand + 0.1, 0))
	root.AssemblyLinearVelocity = Vector3.zero
	return true
end

local function addPortal(part: Instance)
	if not part:IsA("BasePart") or part:FindFirstChild("PortalPrompt") then
		return
	end
	local id = part:GetAttribute("PortalId")
	if typeof(id) == "string" then
		byId[id] = part
	end
	local target = part:GetAttribute("Target")
	if typeof(target) ~= "string" then
		return -- arrival-only portal
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "PortalPrompt"
	prompt.ActionText = part:GetAttribute("Prompt") or PortalConfig.ActionText
	prompt.ObjectText = part:GetAttribute("Place") or PortalConfig.ObjectText
	prompt.MaxActivationDistance = PortalConfig.PromptDistance
	prompt.HoldDuration = PortalConfig.PromptHoldTime
	prompt.RequiresLineOfSight = false
	prompt.Triggered:Connect(function(player)
		PortalService.Send(player, target)
	end)
	prompt.Parent = part
end

function PortalService.Start()
	for _, part in CollectionService:GetTagged(PortalConfig.Tag) do
		addPortal(part)
	end
	CollectionService:GetInstanceAddedSignal(PortalConfig.Tag):Connect(addPortal)
	Players.PlayerRemoving:Connect(function(player)
		lastUse[player] = nil
	end)
end

return PortalService
