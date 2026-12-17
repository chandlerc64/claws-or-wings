--[[
	PortalService - every BasePart tagged PortalConfig.Tag is a portal (same server, no TeleportService).
	A portal with a Target sends the player to the portal whose PortalId matches it: by a ProximityPrompt, or by
	walking into the part's box when it has Walk = true. The client fades to black around the move (PortalEvent).
	Routes: PortalService.SetRoute(portalId, fn(player, portal)) replaces the default "go to Target" for one portal,
	so the dungeon-run system (plan item 5) can build a run / gather a party at the CryptGate without touching parts.
	Setup and knobs: PortalConfig.
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PortalConfig = require(ReplicatedStorage.Shared.Config.PortalConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)

local PortalService = {}

local byId = {} -- [PortalId] = BasePart
local walkIns: { BasePart } = {}
local routes = {} -- [PortalId] = fn(player, portal)
local lastUse = {} -- [Player] = os.clock()
local busy = {} -- [Player] = true while a fade + move is running
local event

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

local function alive(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if humanoid and root and humanoid.Health > 0 then
		return character, humanoid, root
	end
	return nil
end

-- Move the player to the portal `targetId` now (no fade). Returns false if the player or target is missing.
function PortalService.Place(player: Player, targetId: string): boolean
	local character, humanoid, root = alive(player)
	local target = PortalService.Find(targetId)
	if not target then
		warn(`[PortalService] no portal with PortalId "{targetId}"`)
		return false
	end
	if not character then
		return false
	end
	local stand = humanoid.HipHeight + root.Size.Y / 2
	character:PivotTo(PortalService.ArrivalCFrame(target) + Vector3.new(0, stand + 0.1, 0))
	root.AssemblyLinearVelocity = Vector3.zero
	return true
end

-- Fade the player's screen out, move them to `targetId`, fade back in. Cooldown and one move at a time.
function PortalService.Send(player: Player, targetId: string): boolean
	if busy[player] or not alive(player) or not PortalService.Find(targetId) then
		return false
	end
	local now = os.clock()
	if lastUse[player] and now - lastUse[player] < PortalConfig.Cooldown then
		return false
	end
	lastUse[player] = now
	busy[player] = true
	event:Fire(player, { Phase = "Out", Target = targetId })
	task.delay(PortalConfig.FadeOut, function()
		local ok = PortalService.Place(player, targetId)
		lastUse[player] = os.clock()
		task.wait(PortalConfig.FadeHold)
		busy[player] = nil
		if player.Parent then
			event:Fire(player, { Phase = "In", Target = targetId, Moved = ok })
		end
	end)
	return true
end

function PortalService.SetRoute(portalId: string, fn: ((Player, BasePart) -> ())?)
	routes[portalId] = fn
end

local function enter(player: Player, part: BasePart)
	local id = part:GetAttribute("PortalId")
	local route = typeof(id) == "string" and routes[id]
	if route then
		route(player, part)
		return
	end
	local target = part:GetAttribute("Target")
	if typeof(target) == "string" then
		PortalService.Send(player, target)
	end
end

local function addPortal(part: Instance)
	if not part:IsA("BasePart") or part:FindFirstChild("PortalPrompt") or table.find(walkIns, part) then
		return
	end
	local id = part:GetAttribute("PortalId")
	if typeof(id) == "string" then
		byId[id] = part
	end
	if typeof(part:GetAttribute("Target")) ~= "string" then
		return -- arrival-only pad
	end
	if part:GetAttribute("Walk") then
		table.insert(walkIns, part)
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "PortalPrompt"
	prompt.ActionText = part:GetAttribute("Prompt") or PortalConfig.ActionText
	prompt.ObjectText = part:GetAttribute("Place") or PortalConfig.ObjectText
	prompt.MaxActivationDistance = PortalConfig.PromptDistance
	prompt.HoldDuration = PortalConfig.PromptHoldTime
	prompt.RequiresLineOfSight = false
	prompt.Triggered:Connect(function(player)
		enter(player, part)
	end)
	prompt.Parent = part
end

local function inside(part: BasePart, point: Vector3): boolean
	local p = part.CFrame:PointToObjectSpace(point)
	local h = part.Size / 2
	return math.abs(p.X) <= h.X and math.abs(p.Y) <= h.Y and math.abs(p.Z) <= h.Z
end

local function checkWalkIns()
	for i = #walkIns, 1, -1 do
		if not walkIns[i].Parent then
			table.remove(walkIns, i)
		end
	end
	if #walkIns == 0 then
		return
	end
	for _, player in Players:GetPlayers() do
		local _, _, root = alive(player)
		if root and not busy[player] then
			for _, part in walkIns do
				if inside(part, root.Position) then
					enter(player, part)
					break
				end
			end
		end
	end
end

function PortalService.Start()
	event = Net.Get("PortalEvent")
	for _, part in CollectionService:GetTagged(PortalConfig.Tag) do
		addPortal(part)
	end
	CollectionService:GetInstanceAddedSignal(PortalConfig.Tag):Connect(addPortal)
	Players.PlayerRemoving:Connect(function(player)
		lastUse[player] = nil
		busy[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(PortalConfig.WalkCheck)
			checkWalkIns()
		end
	end)
end

return PortalService
