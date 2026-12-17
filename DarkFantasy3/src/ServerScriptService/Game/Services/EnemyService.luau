--[[
	EnemyService - crypt enemies: spawning per area, AI, attacks, death (EnemyConfig has the rules and numbers).

	Each enemy is an Enemy object around a Model (Humanoid + HumanoidRootPart, tagged CombatConfig.EnemyTag) that
	lives in <area folder>.Enemies. One Heartbeat drives every enemy's Think on EnemyConfig.Think. Player attacks
	reach enemies through CombatService (the tag); enemies hurt players only with CombatService.DamagePlayer.

	Animation: the server plays the body's tracks (EnemyConfig Animations; they replicate): idle/walk by movement,
	windup with the telegraph, attack at the strike (damage on the attack's KeyframeMarker), hit when hurt outside an
	attack, death before the body breaks.

	Client feedback: the telegraph is CombatService.Broadcast({ Kind = "Windup" }) (CombatController draws it);
	arrows and deaths go out on EnemyEvent (EnemyController):
	  { Kind = "Arrow", Id, Origin, Dir, Speed, Range }   { Kind = "ArrowEnd", Id, Position }
	  { Kind = "Lunge", Target }                          { Kind = "Death", Target, Position, Delay }
	  { Kind = "Slam", Target, Position, Radius }        (the Bellwarden: area hit where its clapper lands)

	API:
	  EnemyService.Died:Connect(function(model, typeName, killer: Player?, position) end)   loot hook (plan item 6)
	  EnemyService.Spawn(typeName, cframe, parent?, room?) -> Model                          a one-off enemy (tests, bosses,
                                                                                         dungeon runs); room =
                                                                                         { CFrame, Size } leashes it
                                                                                         to that box (EnemyConfig.Leash)
	  EnemyService.All() -> { Model }
	  EnemyService.SetAreaActive(name, on)                                                  spawning on / off per area
  EnemyService.Remove(model)                                                             despawn now (no Died)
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
	local bodyName = spec.Body or typeName -- a variant (a boss) can wear another type's body
	local template = folder and folder:FindFirstChild(bodyName)
	if not template then
		warn(`[EnemyService] no body for {typeName} in ServerStorage.{Config.BodiesFolder}: using a PLACEHOLDER`)
	end
	local model = if template then template:Clone() else placeholderBody(bodyName, spec)
	model.Name = typeName
	if spec.Scale and spec.Scale ~= 1 then
		model:ScaleTo(spec.Scale) -- joints and animations scale with it; HipHeight is set from the spec below
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		humanoid = Instance.new("Humanoid")
		humanoid.RigType = Enum.HumanoidRigType.R15 -- R15 honours HipHeight on a legless rig
		humanoid.Parent = model
	end
	if not humanoid:FindFirstChildOfClass("Animator") then
		Instance.new("Animator").Parent = humanoid
	end
	if spec.ArrowPart then
		local arrow = model:FindFirstChild(spec.ArrowPart)
		if arrow and arrow:IsA("BasePart") then
			arrow.Transparency = 1 -- shown only between `nock` and `release`
		end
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

function Enemy.new(typeName: string, cframe: CFrame, parent: Instance, home: Vector3?, room: { CFrame: CFrame, Size: Vector3 }?)
	local self = setmetatable({}, Enemy)
	self.room = room
	self.outsideSince = nil :: number? -- when the target was first seen outside the room
	self.provokedAt = -math.huge -- when a player last hurt it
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
	self.tracks = {} :: { [string]: AnimationTrack }
	self.base = nil :: string? -- "idle" / "walk", whichever loop is playing
	self:loadAnimations()
	self:setBase("idle")
	self.lastHealth = self.humanoid.Health

	self.humanoid.HealthChanged:Connect(function(health)
		if health < self.lastHealth then
			self:react()
		end
		self.lastHealth = health
		self:onHurt()
	end)
	self.humanoid.Died:Once(function()
		self:die()
	end)
	return self
end

-- Animation ------------------------------------------------------------------------------------------------------

function Enemy:loadAnimations()
	local ids = self.spec.Animations
	local animator = self.humanoid:FindFirstChildOfClass("Animator")
	if not ids or not animator or self.model:GetAttribute("Placeholder") then
		return
	end
	for name, id in ids do
		local animation = Instance.new("Animation")
		animation.AnimationId = "rbxassetid://" .. id
		local ok, track = pcall(function()
			return animator:LoadAnimation(animation)
		end)
		if ok then
			self.tracks[name] = track
		else
			warn(`[EnemyService] {self.type} {name}: {track}`)
		end
	end
end

function Enemy:play(name: string, fade: number?, speed: number?): AnimationTrack?
	local track = self.tracks[name]
	if track then
		track:Play(fade or 0.1, 1, speed or 1)
	end
	return track
end

-- The movement loop: idle when still, walk (the wraith's float) when moving, paced to the real ground speed.
function Enemy:setBase(name: string)
	local track = self.tracks[name]
	if self.base ~= name then
		local old = self.base and self.tracks[self.base]
		if old then
			old:Stop(0.25)
		end
		self.base = name
		if track then
			track:Play(0.25)
		end
	end
	if track and name == "walk" and self.spec.WalkCycleSpeed > 0 then
		local speed = flat(self.root.AssemblyLinearVelocity).Magnitude
		track:AdjustSpeed(math.clamp(speed / self.spec.WalkCycleSpeed, 0.6, 1.6))
	end
end

function Enemy:updateMovementAnim()
	if self.state == "Dead" then
		return
	end
	local moving = flat(self.root.AssemblyLinearVelocity).Magnitude > 1.5
	self:setBase(if moving and self.state ~= "Attack" then "walk" else "idle")
end

-- Hit react: a flinch on every hit, except over a windup or a strike (the telegraph is the player's window).
function Enemy:react()
	if self.state == "Dead" or self.state == "Attack" then
		return
	end
	self:play("hit", 0.05)
end

-- Run fn once when `track` reaches marker `name`, or `fallback` seconds after now if the marker never comes
-- (an unloaded animation, a dropped frame). Returns nothing; fn gets no arguments.
local function onMarker(track: AnimationTrack?, name: string, fallback: number, fn: () -> ())
	local done = false
	local connection
	local function fire()
		if done then
			return
		end
		done = true
		if connection then
			connection:Disconnect()
		end
		fn()
	end
	if track then
		connection = track:GetMarkerReachedSignal(name):Connect(fire)
	end
	task.delay(fallback, fire)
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

-- Room leash: is `position` inside this enemy's room (grown by `margin`)? Always true without a room.
function Enemy:inRoom(position: Vector3, margin: number): boolean
	local room = self.room
	if not room then
		return true
	end
	local rel = room.CFrame:PointToObjectSpace(position)
	local half = room.Size / 2
	return math.abs(rel.X) <= half.X + margin and math.abs(rel.Z) <= half.Z + margin and math.abs(rel.Y) <= half.Y + margin
end

-- `position` pulled inside the room, `inset` studs from its walls (unchanged without a room).
function Enemy:clampToRoom(position: Vector3, inset: number): Vector3
	local room = self.room
	if not room then
		return position
	end
	local rel = room.CFrame:PointToObjectSpace(position)
	local hx, hz = math.max(0, room.Size.X / 2 - inset), math.max(0, room.Size.Z / 2 - inset)
	return room.CFrame:PointToWorldSpace(Vector3.new(math.clamp(rel.X, -hx, hx), rel.Y, math.clamp(rel.Z, -hz, hz)))
end

-- Give up the target and walk home (keeping its health after a room give-up unless Leash.Heal).
function Enemy:giveUp()
	self.target, self.outsideSince, self.state = nil, nil, "Return"
	self.healOnReturn = self.room == nil or Config.Leash.Heal
end

function Enemy:findTarget(): Player?
	local best, bestDistance = nil, self.spec.NoticeRange
	for _, p in Players:GetPlayers() do
		local root = livingRoot(p)
		if root and self:inRoom(root.Position, Config.Leash.Margin) then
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
		if attacker then
			self.provokedAt = time()
		end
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
	self:updateMovementAnim()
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
			if self.healOnReturn ~= false then
				self.humanoid.Health = self.humanoid.MaxHealth
			end
			self.healOnReturn = nil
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
	local L = Config.Leash
	local root = self.target and livingRoot(self.target)
	if not root or (not self.room and flat(root.Position - self.home).Magnitude > spec.LeashRange) then
		self:giveUp()
		return
	end
	if not self:inRoom(self.root.Position, L.Stray) then
		self:giveUp() -- pushed out of its room: home first
		return
	end
	-- the target left the room: hold at the wall; drop it after GiveUp seconds outside (or since it last hurt us)
	local outside = not self:inRoom(root.Position, L.Margin)
	if outside then
		self.outsideSince = self.outsideSince or now
		if now - self.outsideSince > L.GiveUp and now - self.provokedAt > L.GiveUp then
			self:giveUp()
			return
		end
	else
		self.outsideSince = nil
	end
	local visible = self:canSee(root)
	if visible then
		self.lastSeen = now
	elseif now - self.lastSeen > Config.LoseAfter then
		self:giveUp()
		return
	end
	local offset = flat(root.Position - self.root.Position)
	local distance = offset.Magnitude
	local attack = spec.Attack
	-- only hit back at a target outside the room while provoked (it hurt us within GiveUp seconds)
	local mayAttack = not outside or now - self.provokedAt <= L.GiveUp
	if visible and distance <= attack.Range and mayAttack then
		if spec.KeepAway and distance < spec.KeepAway then
			-- archers back off from players who close in (and still shoot if cornered)
			local away = if distance > 0.1 then -offset.Unit else self.root.CFrame.LookVector
			self:moveTo(self:clampToRoom(self.root.Position + away * 8, L.Inset))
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
	if self.room then
		local goal = self:clampToRoom(root.Position, L.Inset)
		if flat(goal - self.root.Position).Magnitude < 1.5 then
			self:stop() -- at the wall: wait for the target to come back in
			self:face(root.Position)
			return
		end
		self:approach(goal, visible)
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
	self:setBase("idle")
	self:play("windup", 0.1)
	self:showArrow(true) -- the archer's windup starts on `nock`
	local aimAt = targetRoot.Position
	task.delay(attack.Windup, function()
		if self.state ~= "Attack" then
			return
		end
		if targetRoot.Parent then
			aimAt = targetRoot.Position -- archers and ghouls track you through the wind-up; dodge late
			self:face(aimAt)
		end
		local windup = self.tracks.windup
		local track = self:play("attack", 0.05)
		if windup then
			windup:Stop(0.05)
		end
		-- the hit lands on the attack's marker (strike / release), MarkerAt seconds in
		onMarker(track, self.spec.Marker, self.spec.MarkerAt + 0.1, function()
			if self.state ~= "Attack" then
				return
			end
			if targetRoot.Parent and attack.Kind ~= "Lunge" then
				aimAt = targetRoot.Position
			end
			if attack.Kind == "Melee" then
				self:strike(attack.Range + 1, attack.Arc, attack.Damage)
				self:recover(0.35)
			elseif attack.Kind == "Arrow" then
				self:shoot(aimAt)
				self:recover(0.4)
			elseif attack.Kind == "Lunge" then
				self:lunge(aimAt)
			elseif attack.Kind == "Slam" then
				self:slam()
				self:recover(0.6)
			end
		end)
	end)
end

function Enemy:showArrow(on: boolean)
	local arrow = self.spec.ArrowPart and self.model:FindFirstChild(self.spec.ArrowPart)
	if arrow and arrow:IsA("BasePart") then
		arrow.Transparency = if on then 0 else 1
	end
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

-- Where the slam lands: the floor under the weapon part (the Bellwarden's bell clapper) at the strike marker. The
-- server can read the part a frame late on a track's first play (playtest: still overhead, 10 studs up and 1.3 off),
-- so a part that isn't down near the floor yet falls back to Offset, the clapper's root-relative spot at the marker
-- from the animation itself.
function Enemy:slamPoint(): Vector3
	local attack = self.spec.Attack
	local floorY = self.root.Position.Y - self.spec.HipHeight - self.root.Size.Y / 2
	local part = attack.Part and self.model:FindFirstChild(attack.Part)
	local at = if part and part:IsA("BasePart") and part.Position.Y - floorY < 3
		then part.Position
		else self.root.CFrame:PointToWorldSpace(attack.Offset or Vector3.new(0, 0, -attack.Range))
	return Vector3.new(at.X, floorY, at.Z)
end

-- Area hit around the slam point: every player within Radius (flat) and near the floor's height.
function Enemy:slam()
	local attack = self.spec.Attack
	local at = self:slamPoint()
	send({ Kind = "Slam", Target = self.model, Position = at, Radius = attack.Radius })
	for _, p in Players:GetPlayers() do
		local root = livingRoot(p)
		if root and flat(root.Position - at).Magnitude <= attack.Radius and math.abs(root.Position.Y - at.Y) < 7 then
			CombatService.DamagePlayer(p, attack.Damage, at)
		end
	end
end

function Enemy:shoot(aimAt: Vector3)
	local attack = self.spec.Attack
	-- the shot leaves from the nocked Arrow part (hidden as it goes); placeholders shoot from the eyes
	local arrowPart = self.spec.ArrowPart and self.model:FindFirstChild(self.spec.ArrowPart)
	local origin = if arrowPart and arrowPart:IsA("BasePart")
		then arrowPart.Position
		else self:eye() + self.root.CFrame.LookVector * 1.5
	self:showArrow(false)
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
	if self.room then
		-- a lunge never carries it out of its room
		local stop = self:clampToRoom(self.root.Position + dir * distance, Config.Leash.LungeInset)
		distance = math.min(distance, math.max(0, flat(stop - self.root.Position):Dot(dir)))
	end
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
	diedEvent:Fire(self.model, self.type, killer, position) -- loot hook (item 6): fires at the moment of death
	-- the death animation plays first, on a pinned root (a Dead humanoid would topple); then the body freezes and fades
	local deathTime = 0
	local death = self.tracks.death
	if death then
		deathTime = self.spec.DeathTime or 1.5
		for name, track in self.tracks do
			if name ~= "death" then
				track:Stop(0.1)
			end
		end
		self.root.Anchored = true
		death:Play(0.08)
	end
	self:showArrow(false)
	for _, d in self.model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanQuery = false -- no more hits on the corpse
		end
	end
	send({ Kind = "Death", Target = self.model, Position = position, Delay = deathTime })
	task.delay(deathTime, function()
		if not self.model.Parent then
			return
		end
		-- The collapse IS the death animation: freeze its last pose (every part anchored where it lies, joints gone,
		-- nothing collides) and let EnemyController fade it out. A physics tumble after the collapse started parts
		-- inside the floor collider and they fell through the crypt (playtest 2026-12-17).
		if death then
			death:AdjustSpeed(0)
		end
		for _, d in self.model:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide = false
			end
		end
		for _, d in self.model:GetDescendants() do
			if d:IsA("WeldConstraint") or d:IsA("Motor6D") then
				d:Destroy()
			end
		end
	end)
	task.delay(deathTime + Config.CorpseTime, function()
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

function EnemyService.Spawn(typeName: string, cframe: CFrame, parent: Instance?, room: { CFrame: CFrame, Size: Vector3 }?): Model
	assert(Config.Types[typeName], `[EnemyService] unknown enemy type {typeName}`)
	return Enemy.new(typeName, cframe, parent or workspace, cframe.Position, room).model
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

-- Remove an enemy now (no death, no Died, no loot): run cleanup (DungeonService) and admin.
function EnemyService.Remove(model: Model)
	local enemy = enemies[model]
	if enemy then
		enemy:destroy()
	elseif model then
		model:Destroy()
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
