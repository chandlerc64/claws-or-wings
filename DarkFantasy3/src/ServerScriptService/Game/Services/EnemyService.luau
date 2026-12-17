--[[
	EnemyService - crypt enemies: spawning per area, AI, attacks, death (EnemyConfig has the rules and numbers).

	Each enemy is an Enemy object around a Model (Humanoid + HumanoidRootPart, tagged CombatConfig.EnemyTag) that
	lives in <area folder>.Enemies. One Heartbeat drives every enemy's Think on EnemyConfig.Think. Player attacks
	reach enemies through CombatService (the tag); enemies hurt players only with CombatService.DamagePlayer.

	Client feedback: the telegraph is CombatService.Broadcast({ Kind = "Windup" }) (CombatController draws it);
	arrows and deaths go out on EnemyEvent (EnemyController):
	  { Kind = "Arrow", Id, Origin, Dir, Speed, Range }   { Kind = "ArrowEnd", Id, Position }
	  { Kind = "Lunge", Target }                          { Kind = "Death", Target, Position }

	API:
	  EnemyService.Died:Connect(function(model, typeName, killer: Player?, position) end)   loot hook (plan item 6)
	  EnemyService.Spawn(typeName, cframe, parent?) -> Model                                 a one-off enemy (tests, bosses)
	  EnemyService.All() -> { Model }
	  EnemyService.SetAreaActive(name, on)                                                  spawning on / off per area
]]
local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Config = require(ReplicatedStorage.Shared.Config.EnemyConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local CombatService = require(script.Parent.CombatService)

local EnemyService = {}

local diedEvent = Instance.new("BindableEvent")
EnemyService.Died = diedEvent.Event

local event -- EnemyEvent bridge
local enemies: { [Model]: any } = {}
local arrowId = 0

local function send(payload)
	event:Fire(Net.All(), payload)
end

-- Players --------------------------------------------------------------------------------------------------

local function livingRoot(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health > 0 then
		return character:FindFirstChild("HumanoidRootPart") :: BasePart?
	end
	return nil
end

local function characters(): { Instance }
	local list = {}
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(list, p.Character)
		end
	end
	return list
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

-- Bodies ---------------------------------------------------------------------------------------------------

-- A clearly flagged stand-in until Forge's rigged creatures land in ServerStorage[Config.BodiesFolder].
local function placeholderBody(typeName: string, spec): Model
	local look = spec.Placeholder
	local model = Instance.new("Model")
	model.Name = typeName
	model:SetAttribute("Placeholder", true)
	local h, w = look.Height, look.Width
	local root = Instance.new("Part") -- taste-ok: blender-not-parts invisible HumanoidRootPart collider
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(w, 2, math.max(w * 0.6, 1.2))
	root.Transparency = 1
	root.CanCollide = true
	root.Parent = model
	model.PrimaryPart = root
	-- body parts are placed in world space from the feet (the root sits at HipHeight + 1 above them)
	local feetCF = root.CFrame * CFrame.new(0, -(spec.HipHeight + 1), 0)
	local function part(name: string, size: Vector3, cframe: CFrame, material: Enum.Material, color: Color3, shape: Enum.PartType?)
		local p = Instance.new("Part") -- taste-ok: blender-not-parts PLACEHOLDER enemy body until Forge's creature models land
		p.Name = "PLACEHOLDER_" .. name
		p.Size = size
		if shape then
			p.Shape = shape
		end
		p.Material, p.Color = material, color
		p.CanCollide, p.Massless, p.CastShadow = false, true, true
		p.CFrame = cframe
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = root, p
		weld.Parent = p
		p.Parent = model
		return p
	end
	local hunch = math.rad(look.Hunch)
	local skin = if typeName == "BoneArcher"
		then Enum.Material.Limestone
		elseif typeName == "CryptWraith" then Enum.Material.Fabric
		else Enum.Material.Slate
	part("Lower", Vector3.new(w * 0.75, h * 0.45, w * 0.5), feetCF * CFrame.new(0, h * 0.225, 0), skin, look.Color:Lerp(Color3.new(), 0.25))
	local torsoCF = feetCF * CFrame.new(0, h * 0.6, 0) * CFrame.Angles(-hunch, 0, 0)
	part("Torso", Vector3.new(w, h * 0.34, w * 0.55), torsoCF, skin, look.Color)
	local headCF = torsoCF * CFrame.new(0, h * 0.17 + w * 0.22, 0)
	part("Head", Vector3.one * w * 0.45, headCF, skin, look.Color, Enum.PartType.Ball)
	local armLength = if typeName == "CryptGhoul" then h * 0.55 else h * 0.4
	for side = -1, 1, 2 do
		local armCF = feetCF * CFrame.new(side * (w * 0.5 + 0.25), h * 0.7 - armLength / 2, -0.3) * CFrame.Angles(math.rad(-15), 0, side * math.rad(6))
		part("Arm", Vector3.new(0.45, armLength, 0.45), armCF, skin, look.Color)
		part("Eye", Vector3.one * 0.22, headCF * CFrame.new(side * w * 0.1, w * 0.04, -w * 0.21), Enum.Material.Neon, look.Eyes, Enum.PartType.Ball)
	end
	if typeName == "BoneArcher" then
		part("Bow", Vector3.new(0.18, 4.2, 0.18), feetCF * CFrame.new(-(w * 0.5 + 0.5), h * 0.55, -0.9), Enum.Material.Wood, Color3.fromRGB(58, 42, 30))
	elseif typeName == "CryptWraith" then
		local glow = Instance.new("PointLight")
		glow.Color, glow.Range, glow.Brightness = look.Eyes, 7, 0.8
		glow.Parent = model:FindFirstChild("PLACEHOLDER_Head")
	end
	return model
end

local function makeBody(typeName: string): Model
	local spec = Config.Types[typeName]
	local folder = ServerStorage:FindFirstChild(Config.BodiesFolder)
	local template = folder and folder:FindFirstChild(typeName)
	local model = if template then template:Clone() else placeholderBody(typeName, spec)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		humanoid = Instance.new("Humanoid")
		humanoid.RigType = Enum.HumanoidRigType.R15 -- R15 honours HipHeight on a legless rig
		humanoid.Parent = model
	end
	humanoid.DisplayName = spec.DisplayName
	humanoid.MaxHealth, humanoid.Health = spec.Health, spec.Health
	humanoid.WalkSpeed = spec.WalkSpeed
	humanoid.HipHeight = spec.HipHeight
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.DisplayWhenDamaged
	humanoid.NameDisplayDistance, humanoid.HealthDisplayDistance = 30, 30
	humanoid.BreakJointsOnDeath = false -- EnemyService breaks the body itself (welds + fade)
	model:SetAttribute("EnemyType", typeName)
	model:AddTag(CombatConfig.EnemyTag)
	return model
end

-- Enemy object ---------------------------------------------------------------------------------------------

local Enemy = {}
Enemy.__index = Enemy

function Enemy.new(typeName: string, cframe: CFrame, parent: Instance, home: Vector3?)
	local self = setmetatable({}, Enemy)
	self.type = typeName
	self.spec = Config.Types[typeName]
	self.model = makeBody(typeName)
	self.humanoid = self.model:FindFirstChildOfClass("Humanoid")
	self.root = self.model.PrimaryPart or self.model:FindFirstChild("HumanoidRootPart")
	self.model:PivotTo(cframe + Vector3.new(0, self.spec.HipHeight + 1, 0))
	self.home = home or cframe.Position
	self.state = "Idle"
	self.target = nil :: Player?
	self.lastSeen = 0
	self.attackReady = 0
	self.path = nil
	self.waypoint = 0
	self.pathAt = 0
	self.nextThink = time() + math.random() * Config.Think -- stagger
	self.model.Parent = parent
	self.root:SetNetworkOwner(nil) -- the server moves enemies
	enemies[self.model] = self

	self.humanoid.HealthChanged:Connect(function()
		self:onHurt()
	end)
	self.humanoid.Died:Once(function()
		self:die()
	end)
	return self
end

function Enemy:eye(): Vector3
	return self.root.Position + Vector3.new(0, Config.EyeHeight, 0)
end

function Enemy:canSee(root: BasePart): boolean
	local from = self:eye()
	local to = root.Position + Vector3.new(0, 1, 0)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local exclude = characters()
	table.insert(exclude, self.model.Parent)
	params.FilterDescendantsInstances = exclude
	return workspace:Raycast(from, to - from, params) == nil
end

function Enemy:findTarget(): Player?
	local best, bestDistance = nil, self.spec.NoticeRange
	for _, p in Players:GetPlayers() do
		local root = livingRoot(p)
		if root then
			local distance = (root.Position - self.root.Position).Magnitude
			if distance < bestDistance and self:canSee(root) then
				best, bestDistance = p, distance
			end
		end
	end
	return best
end

function Enemy:onHurt()
	if self.state == "Dead" or self.humanoid.Health >= self.humanoid.MaxHealth then
		return
	end
	if self.state == "Idle" or self.state == "Return" then
		local attacker = Players:GetPlayerByUserId(self.model:GetAttribute("LastAttacker") or 0)
		if attacker and livingRoot(attacker) then
			self.target = attacker
			self.lastSeen = time()
			self.state = "Chase"
		end
	end
end

function Enemy:moveTo(position: Vector3)
	self.humanoid:MoveTo(position)
end

function Enemy:stop()
	self.humanoid:MoveTo(self.root.Position)
	self.path = nil
end

-- Walk toward a point: straight when it can see it, along a path (refreshed every PathRefresh s) when it can't.
function Enemy:approach(position: Vector3, visible: boolean)
	if visible then
		self.path = nil
		self:moveTo(position)
		return
	end
	local now = time()
	if not self.path or now - self.pathAt > Config.PathRefresh then
		self.pathAt = now
		local path = PathfindingService:CreatePath(Config.PathAgent)
		local ok = pcall(function()
			path:ComputeAsync(self.root.Position - Vector3.new(0, self.spec.HipHeight, 0), position)
		end)
		if ok and path.Status == Enum.PathStatus.Success then
			self.path = path:GetWaypoints()
			self.waypoint = 2
		else
			self.path = nil
			self:moveTo(position) -- no path: push straight at it
			return
		end
	end
	local waypoints = self.path
	if waypoints and waypoints[self.waypoint] then
		local point = waypoints[self.waypoint].Position
		if flat(point - self.root.Position).Magnitude < 3 then
			self.waypoint += 1
			point = if waypoints[self.waypoint] then waypoints[self.waypoint].Position else position
		end
		self:moveTo(point)
	end
end

function Enemy:face(position: Vector3)
	local at = self.root.Position
	local dir = flat(position - at)
	if dir.Magnitude > 0.1 then
		self.root.CFrame = CFrame.lookAt(at, at + dir)
	end
end

function Enemy:think()
	if self.state == "Dead" or self.state == "Attack" then
		return
	end
	local now = time()
	local spec = self.spec

	if self.state == "Idle" then
		local target = self:findTarget()
		if target then
			self.target, self.lastSeen, self.state = target, now, "Chase"
		end
		return
	end

	if self.state == "Return" then
		if flat(self.home - self.root.Position).Magnitude < 4 then
			self:stop()
			self.humanoid.Health = self.humanoid.MaxHealth
			self.state = "Idle"
		else
			self:approach(self.home, false)
		end
		local target = self:findTarget()
		if target then
			self.target, self.lastSeen, self.state = target, now, "Chase"
		end
		return
	end

	-- Chase
	local root = self.target and livingRoot(self.target)
	if not root or flat(root.Position - self.home).Magnitude > spec.LeashRange then
		self.target, self.state = nil, "Return"
		return
	end
	local visible = self:canSee(root)
	if visible then
		self.lastSeen = now
	elseif now - self.lastSeen > Config.LoseAfter then
		self.target, self.state = nil, "Return"
		return
	end
	local offset = flat(root.Position - self.root.Position)
	local distance = offset.Magnitude
	local attack = spec.Attack
	if visible and distance <= attack.Range then
		if spec.KeepAway and distance < spec.KeepAway then
			-- archers back off from players who close in (and still shoot if cornered)
			local away = if distance > 0.1 then -offset.Unit else self.root.CFrame.LookVector
			self:moveTo(self.root.Position + away * 8)
			if now < self.attackReady then
				return
			end
		end
		if now >= self.attackReady then
			self:attack(root)
			return
		end
		if not spec.KeepAway then
			self:stop()
			self:face(root.Position)
		end
		return
	end
	self:approach(root.Position, visible)
end

-- Attacks ----------------------------------------------------------------------------------------------------

function Enemy:attack(targetRoot: BasePart)
	local attack = self.spec.Attack
	self.state = "Attack"
	self.attackReady = time() + attack.Windup + attack.Cooldown
	self:stop()
	self.humanoid.AutoRotate = false
	self:face(targetRoot.Position)
	CombatService.Broadcast({ Kind = "Windup", Target = self.model, Time = attack.Windup })
	local aimAt = targetRoot.Position
	task.delay(attack.Windup, function()
		if self.state ~= "Attack" then
			return
		end
		if targetRoot.Parent then
			aimAt = targetRoot.Position -- archers and ghouls track you through the wind-up; dodge late
			self:face(aimAt)
		end
		if attack.Kind == "Melee" then
			self:strike(attack.Range + 1, attack.Arc, attack.Damage)
			self:recover(0.35)
		elseif attack.Kind == "Arrow" then
			self:shoot(aimAt)
			self:recover(0.25)
		elseif attack.Kind == "Lunge" then
			self:lunge(aimAt)
		end
	end)
end

function Enemy:recover(seconds: number)
	task.delay(seconds, function()
		if self.state == "Attack" then
			self.humanoid.AutoRotate = true
			self.state = "Chase"
		end
	end)
end

-- Hit every player within range inside the frontal arc.
function Enemy:strike(range: number, arc: number, damage: number)
	local at = self.root.Position
	local look = self.root.CFrame.LookVector
	for _, p in Players:GetPlayers() do
		local root = livingRoot(p)
		if root then
			local offset = flat(root.Position - at)
			local angle = if offset.Magnitude < 0.1 then 0 else math.deg(math.acos(math.clamp(offset.Unit:Dot(flat(look).Unit), -1, 1)))
			if offset.Magnitude <= range and angle <= arc / 2 and math.abs(root.Position.Y - at.Y) < 6 then
				CombatService.DamagePlayer(p, damage, at)
			end
		end
	end
end

function Enemy:shoot(aimAt: Vector3)
	local attack = self.spec.Attack
	local origin = self:eye() + self.root.CFrame.LookVector * 1.5
	local dir = ((aimAt + Vector3.new(0, 0.8, 0)) - origin).Unit
	arrowId += 1
	local id = arrowId
	send({ Kind = "Arrow", Id = id, Origin = origin, Dir = dir, Speed = attack.Speed, Range = attack.Range })
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { self.model.Parent }
	local travelled, position = 0, origin
	local connection
	connection = RunService.Heartbeat:Connect(function(dt)
		local step = math.min(attack.Speed * dt, attack.Range - travelled)
		local result = workspace:Spherecast(position, attack.Radius, dir * step, params)
		if result then
			connection:Disconnect()
			local victim = Players:GetPlayerFromCharacter(result.Instance:FindFirstAncestorWhichIsA("Model"))
			if victim then
				CombatService.DamagePlayer(victim, attack.Damage, origin)
			end
			send({ Kind = "ArrowEnd", Id = id, Position = result.Position })
			return
		end
		position += dir * step
		travelled += step
		if travelled >= attack.Range then
			connection:Disconnect()
			send({ Kind = "ArrowEnd", Id = id, Position = position })
		end
	end)
end

function Enemy:lunge(aimAt: Vector3)
	local attack = self.spec.Attack
	local offset = flat(aimAt - self.root.Position)
	local dir = if offset.Magnitude > 0.1 then offset.Unit else self.root.CFrame.LookVector
	-- stop short of the target: a floating wraith that lunges over a player ends up standing on their head
	local distance = math.clamp(offset.Magnitude - 2.5, 0, attack.Lunge)
	send({ Kind = "Lunge", Target = self.model })
	local attachment = Instance.new("Attachment")
	attachment.Parent = self.root
	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = attachment
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis, velocity.SecondaryTangentAxis = Vector3.xAxis, Vector3.zAxis
	local duration = 0.22
	velocity.PlaneVelocity = Vector2.new(dir.X, dir.Z) * (distance / duration)
	velocity.MaxForce = 1e6
	velocity.Parent = self.root
	local hit = {}
	local t0 = time()
	local connection
	connection = RunService.Heartbeat:Connect(function()
		if self.state == "Dead" or time() - t0 > duration + 0.05 then
			connection:Disconnect()
			attachment:Destroy()
			velocity:Destroy()
			self:recover(0.3)
			return
		end
		local at = self.root.Position
		for _, p in Players:GetPlayers() do
			local root = livingRoot(p)
			if root and not hit[p] and (root.Position - at).Magnitude <= attack.HitRadius then
				hit[p] = true
				CombatService.DamagePlayer(p, attack.Damage, at - dir * 2)
			end
		end
	end)
end

-- Death --------------------------------------------------------------------------------------------------------

function Enemy:die()
	if self.state == "Dead" then
		return
	end
	self.state = "Dead"
	local position = self.root.Position
	local killer = Players:GetPlayerByUserId(self.model:GetAttribute("LastAttacker") or 0)
	self.model:RemoveTag(CombatConfig.EnemyTag)
	send({ Kind = "Death", Target = self.model, Position = position })
	diedEvent:Fire(self.model, self.type, killer, position)
	-- the body falls apart: welds go, parts tumble (no collisions with players), then it is removed
	for _, d in self.model:GetDescendants() do
		if d:IsA("WeldConstraint") or d:IsA("Motor6D") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.CanCollide = d.Name ~= "HumanoidRootPart"
			d.CanQuery = false
		end
	end
	task.delay(Config.CorpseTime, function()
		enemies[self.model] = nil
		self.model:Destroy()
		if self.onRemoved then
			self.onRemoved()
		end
	end)
end

function Enemy:destroy()
	self.state = "Dead"
	enemies[self.model] = nil
	self.model:Destroy()
end

-- Areas ---------------------------------------------------------------------------------------------------------

type Slot = { spec: any, enemy: any?, respawnAt: number }
local areas = {}

local function inBox(area, position: Vector3): boolean
	local p = position - area.config.Origin
	local lo, hi = area.config.Min, area.config.Max
	return p.X >= lo.X and p.X <= hi.X and p.Y >= lo.Y and p.Y <= hi.Y and p.Z >= lo.Z and p.Z <= hi.Z
end

local function spawnSlot(area, slot: Slot)
	local at = area.config.Origin + slot.spec.At
	local enemy = Enemy.new(slot.spec.Type, CFrame.new(at) * CFrame.Angles(0, math.random() * math.pi * 2, 0), area.folder, at)
	slot.enemy = enemy
	enemy.onRemoved = function()
		if slot.enemy == enemy then
			slot.enemy = nil
			slot.respawnAt = time() + area.config.RespawnTime
		end
	end
end

local function clearArea(area)
	for _, slot in area.slots do
		if slot.enemy then
			slot.enemy.onRemoved = nil
			slot.enemy:destroy()
			slot.enemy = nil
		end
		slot.respawnAt = 0
	end
end

local function updateArea(area)
	if not area.active then
		return
	end
	local now = time()
	local roots = {}
	local occupied = false
	for _, p in Players:GetPlayers() do
		local root = livingRoot(p)
		if root then
			table.insert(roots, root)
			if inBox(area, root.Position) then
				occupied = true
			end
		end
	end
	if occupied then
		area.lastOccupied = now
		for _, slot in area.slots do
			if not slot.enemy and now >= slot.respawnAt then
				local spot = area.config.Origin + slot.spec.At
				local clear = true
				if slot.respawnAt > 0 then -- first population ignores the rule; respawns never pop in beside a player
					for _, root in roots do
						if (root.Position - spot).Magnitude < area.config.RespawnClear then
							clear = false
						end
					end
				end
				if clear then
					spawnSlot(area, slot)
				end
			end
		end
	elseif now - area.lastOccupied > Config.DespawnAfter then
		clearArea(area)
	end
end

function EnemyService.Spawn(typeName: string, cframe: CFrame, parent: Instance?): Model
	assert(Config.Types[typeName], `[EnemyService] unknown enemy type {typeName}`)
	return Enemy.new(typeName, cframe, parent or workspace, cframe.Position).model
end

function EnemyService.All(): { Model }
	local list = {}
	for model in enemies do
		table.insert(list, model)
	end
	return list
end

-- Turn an area's spawning on or off (off also removes its living enemies). The dungeon run (plan item 5) and tests
-- use this; areas start active.
function EnemyService.SetAreaActive(name: string, on: boolean)
	for _, area in areas do
		if area.name == name then
			area.active = on
			if not on then
				clearArea(area)
			end
		end
	end
end

-- For tests / admin: the Enemy object behind a model (state, target).
function EnemyService.Get(model: Model)
	return enemies[model]
end

function EnemyService.Start()
	event = Net.Get("EnemyEvent")

	for name, areaConfig in Config.Areas do
		local host = workspace:FindFirstChild(name)
		local folder = Instance.new("Folder")
		folder.Name = "Enemies"
		folder.Parent = host or workspace
		local slots = {}
		for _, spec in areaConfig.Spawns do
			table.insert(slots, { spec = spec, enemy = nil, respawnAt = 0 })
		end
		table.insert(areas, { name = name, config = areaConfig, folder = folder, slots = slots, lastOccupied = -math.huge, active = true })
	end

	local areaClock, thinkClock = 0, 0
	RunService.Heartbeat:Connect(function(dt)
		areaClock += dt
		if areaClock >= 1 then
			areaClock = 0
			for _, area in areas do
				updateArea(area)
			end
		end
		thinkClock += dt
		if thinkClock >= 0.05 then
			thinkClock = 0
			local now = time()
			for _, enemy in enemies do
				if now >= enemy.nextThink then
					enemy.nextThink = now + Config.Think
					enemy:think()
				end
			end
		end
	end)
end

return EnemyService
