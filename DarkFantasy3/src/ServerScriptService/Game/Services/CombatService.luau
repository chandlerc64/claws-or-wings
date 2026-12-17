<<<<<<< src/ServerScriptService/Game/Services/CombatService.luau
--[[
	CombatService - the server half of the combat core (CombatConfig has the rules and numbers).

	The client sends CombatAction { Action = "Attack" | "Ability" | "AbilityEnd", Aim = Vector3 }. The server
	checks alive / cooldown / cost, resolves every hit from its own copy of the world and tells all clients what
	happened on CombatEvent (one table per Fire):
	  { Kind = "Swing",  Character, Class, Combo, Aim }             a melee swing started (others draw the slash)
	  { Kind = "Bolt",   Id, Character, Origin, Dir, Speed, Range } a wizard bolt left the hand
	  { Kind = "BoltEnd", Id, Position }                            it hit something or ran out
	  { Kind = "Nova",   Character, Position, Radius }
	  { Kind = "Dodge",  Character }
	  { Kind = "Hit",    Target, Amount, Position, Crit, Attacker } an enemy took damage
	  { Kind = "Hurt",   Target, Amount, Position, Blocked }        a player took damage
	  { Kind = "Dodged", Target, Position }                         a hit passed through dodge i-frames
	  { Kind = "GuardBreak", Target }
	  { Kind = "Windup", Target, Time }                             an enemy is about to strike (telegraph)

	API for other systems (enemies, traps, the dungeon):
	  CombatService.Broadcast(payload)                                      send a CombatEvent to every client
	  CombatService.DamagePlayer(player, amount, fromPosition?) -> number   damage after block / dodge
	  CombatService.DamageEnemy(model, amount, attacker?, position?)        hurt a tagged enemy
	  CombatService.ClassOf(character) -> string
	  CombatService.Restore(player, health, mana) -> (healed, filled)       potions, the inn (nothing while dead)
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)

local CombatService = {}

type State = {
	player: Player,
	character: Model,
	humanoid: Humanoid,
	root: BasePart,
	class: string,
	stamina: number,
	mana: number,
	maxMana: number, -- the class pool + gear (GearService's GearMana; only for a class with a mana pool)
	lastSpend: number,
	attackReady: number, -- time() when the next attack is allowed
	abilityReady: number,
	combo: number,
	lastSwing: number,
	blocking: boolean,
	guardBrokenUntil: number,
	iframesUntil: number,
	walkSpeed: number,
}

local states: { [Player]: State } = {}
local event -- CombatEvent bridge
local boltId = 0

local function broadcast(payload)
	event:Fire(Net.All(), payload)
end

-- Other systems send combat feedback (e.g. an enemy's { Kind = "Windup", Target, Time } telegraph) through here.
function CombatService.Broadcast(payload)
	broadcast(payload)
end

function CombatService.ClassOf(character: Model): string
	local class = character:GetAttribute(Config.ClassAttribute)
	return if type(class) == "string" and Config.Classes[class] then class else Config.DefaultClass
end

-- A gear bonus GearService mirrors on the player (GearConfig.Attributes: GearHealth / GearMana / GearDamage).
local function gear(player: Player, attribute: string): number
	local value = player:GetAttribute(attribute)
	return if type(value) == "number" then value else 0
end

-- Pools and attributes for the character's class plus its gear. Keeps the health share when either changes mid-life.
local function applyClass(state: State)
	local class = CombatService.ClassOf(state.character)
	local stats = Config.Classes[class]
	local humanoid = state.humanoid
	local share = if humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 1
	local maxHealth = math.max(1, stats.Health + gear(state.player, Config.Gear.Health))
	state.class = class
	state.maxMana = if stats.Mana > 0 then stats.Mana + gear(state.player, Config.Gear.Mana) else 0
	humanoid.MaxHealth = maxHealth
	humanoid.Health = maxHealth * share
	state.stamina = math.min(state.stamina, stats.Stamina)
	state.mana = math.min(state.mana, state.maxMana)
	local c = state.character
	c:SetAttribute("Class", class)
	c:SetAttribute("MaxStamina", stats.Stamina)
	c:SetAttribute("MaxMana", state.maxMana)
	c:SetAttribute("Stamina", state.stamina)
	c:SetAttribute("Mana", state.mana)
end

local function setBlocking(state: State, on: boolean)
	if state.blocking == on then
		return
	end
	state.blocking = on
	state.character:SetAttribute("Blocking", on)
	local block = Config.Classes.Ironbound.Ability
	state.humanoid.WalkSpeed = if on then block.WalkSpeed else state.walkSpeed
end

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	local root = character:WaitForChild("HumanoidRootPart", 10) :: BasePart?
	if not humanoid or not root or character.Parent == nil then
		return
	end
	local stats = Config.Classes[CombatService.ClassOf(character)]
	local state: State = {
		player = player,
		character = character,
		humanoid = humanoid,
		root = root,
		class = "",
		stamina = stats.Stamina,
		mana = math.huge, -- applyClass clamps it to the full pool (class + gear)
		maxMana = 0,
		lastSpend = 0,
		attackReady = 0,
		abilityReady = 0,
		combo = 0,
		lastSwing = 0,
		blocking = false,
		guardBrokenUntil = 0,
		iframesUntil = 0,
		walkSpeed = humanoid.WalkSpeed,
	}
	humanoid.Health = humanoid.MaxHealth
	states[player] = state
	applyClass(state)
	humanoid.Health = humanoid.MaxHealth
	character:GetAttributeChangedSignal(Config.ClassAttribute):Connect(function()
		if states[player] == state then
			-- a new class starts with full pools (a Wizard switched from Ironbound would otherwise start on 0 mana)
			setBlocking(state, false)
			state.stamina, state.mana = math.huge, math.huge
			applyClass(state)
		end
	end)
	humanoid.Died:Once(function()
		if states[player] == state then
			states[player] = nil
		end
	end)
end

local function alive(state: State?): boolean
	return state ~= nil and state.humanoid.Health > 0 and state.character.Parent ~= nil
end

local function spend(state: State, stamina: number, mana: number): boolean
	if state.stamina < stamina or state.mana < mana then
		return false
	end
	state.stamina -= stamina
	state.mana -= mana
	state.lastSpend = time()
	state.character:SetAttribute("Stamina", state.stamina)
	state.character:SetAttribute("Mana", state.mana)
	return true
end

-- The aim the server accepts: a finite unit vector, flattened to the character's yaw for melee boxes.
local function checkAim(state: State, aim: any): Vector3?
	if typeof(aim) ~= "Vector3" or aim ~= aim or aim.Magnitude < 0.5 or aim.Magnitude > 1.5 then
		return nil
	end
	aim = aim.Unit
	local facing = state.root.CFrame.LookVector
	local flat = Vector3.new(aim.X, 0, aim.Z)
	if flat.Magnitude > 0.1 then
		local angle = math.deg(math.acos(math.clamp(flat.Unit:Dot(Vector3.new(facing.X, 0, facing.Z).Unit), -1, 1)))
		if angle > Config.MaxAimAngle then
			return nil
		end
	end
	return aim
end

-- The enemy Model a part belongs to (tagged, with a living Humanoid), or nil.
local function enemyOf(part: BasePart): Model?
	local model = part:FindFirstAncestorWhichIsA("Model")
	while model do
		if CollectionService:HasTag(model, Config.EnemyTag) then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			return if humanoid and humanoid.Health > 0 then model else nil
		end
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return nil
end

local function enemiesIn(parts: { BasePart }): { Model }
	local found, list = {}, {}
	for _, part in parts do
		local model = enemyOf(part)
		if model and not found[model] then
			found[model] = true
			table.insert(list, model)
		end
	end
	return list
end

local function playerCharacters(): { Instance }
	local list = {}
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(list, p.Character)
		end
	end
	return list
end

local function overlapParams(): OverlapParams
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = playerCharacters()
	return params
end

local function knock(model: Model, direction: Vector3, speed: number)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if speed <= 0 or not root or root.Anchored then
		return
	end
	local flat = Vector3.new(direction.X, 0, direction.Z)
	if flat.Magnitude < 0.01 then
		return
	end
	root:ApplyImpulse((flat.Unit * speed + Vector3.new(0, speed * 0.25, 0)) * root.AssemblyMass)
end

-- Dummy bookkeeping (CombatConfig.Dummy): never dies, stands back up, strikes back.
local dummies: { [Model]: { lastHit: number, counterReady: number, broken: boolean } } = {}

local function dummyCounter(model: Model)
	local d = Config.Dummy.Counter
	local info = dummies[model]
	if not info or info.broken or time() < info.counterReady then
		return
	end
	info.counterReady = time() + d.Cooldown + d.Windup
	broadcast({ Kind = "Windup", Target = model, Time = d.Windup })
	task.delay(d.Windup, function()
		if not model.Parent or info.broken then
			return
		end
		local origin = model:GetPivot().Position
		for _, p in Players:GetPlayers() do
			local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root and (Vector3.new(root.Position.X, origin.Y, root.Position.Z) - origin).Magnitude <= d.Range then
				CombatService.DamagePlayer(p, d.Damage, origin)
			end
		end
	end)
end

local function hurtDummy(model: Model, humanoid: Humanoid, amount: number)
	local info = dummies[model]
	if not info then
		info = { lastHit = 0, counterReady = 0, broken = false }
		dummies[model] = info
	end
	if info.broken then
		return
	end
	info.lastHit = time()
	humanoid.Health = math.max(humanoid.Health - amount, 1)
	if humanoid.Health <= 1 then
		info.broken = true
		model:SetAttribute("Broken", true)
		task.delay(Config.Dummy.ResetAfter, function()
			info.broken = false
			model:SetAttribute("Broken", false)
			humanoid.Health = humanoid.MaxHealth
		end)
	else
		dummyCounter(model)
	end
end

function CombatService.DamageEnemy(model: Model, amount: number, attacker: Player?, position: Vector3?, crit: boolean?)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or amount <= 0 then
		return
	end
	if attacker then
		amount *= 1 + gear(attacker, Config.Gear.Damage) -- the attacker's gear (GearDamage = +share)
		model:SetAttribute("LastAttacker", attacker.UserId) -- EnemyService credits the kill / aggroes on it
	end
	amount = math.floor(amount + 0.5)
	if CollectionService:HasTag(model, Config.Dummy.Tag) then
		hurtDummy(model, humanoid, amount)
	else
		humanoid:TakeDamage(amount)
	end
	broadcast({
		Kind = "Hit",
		Target = model,
		Amount = amount,
		Position = position or model:GetPivot().Position,
		Crit = crit == true,
		Attacker = attacker,
	})
end

-- Heals and refills mana (potions, the inn). Returns how much was actually restored (0, 0 while dead).
function CombatService.Restore(player: Player, health: number, mana: number): (number, number)
	local state = states[player]
	if not alive(state) then
		return 0, 0
	end
	local humanoid = state.humanoid
	local healed = math.min(health, humanoid.MaxHealth - humanoid.Health)
	local filled = math.min(mana, state.maxMana - state.mana)
	if healed > 0 then
		humanoid.Health += healed
	end
	if filled > 0 then
		state.mana += filled
		state.character:SetAttribute("Mana", math.floor(state.mana * 10 + 0.5) / 10)
	end
	return healed, filled
end

function CombatService.DamagePlayer(player: Player, amount: number, fromPosition: Vector3?): number
	local state = states[player]
	if not alive(state) or amount <= 0 then
		return 0
	end
	local now = time()
	local position = state.root.Position
	if now < state.iframesUntil then
		broadcast({ Kind = "Dodged", Target = state.character, Position = position })
		return 0
	end
	local blocked = false
	if state.blocking and fromPosition then
		local block = Config.Classes.Ironbound.Ability
		local toSource = fromPosition - position
		local flat = Vector3.new(toSource.X, 0, toSource.Z)
		local look = state.root.CFrame.LookVector
		local frontal = flat.Magnitude < 0.01
			or math.deg(math.acos(math.clamp(flat.Unit:Dot(Vector3.new(look.X, 0, look.Z).Unit), -1, 1)))
				<= block.FrontAngle / 2
		if frontal then
			local stopped = amount * block.BlockReduction
			local cost = stopped * block.StaminaPerDamage
			if state.stamina >= cost then
				state.stamina -= cost
				amount -= stopped
				blocked = true
			else
				-- not enough stamina: the guard breaks and the rest of the hit lands
				amount -= stopped * (state.stamina / cost)
				state.stamina = 0
				state.guardBrokenUntil = now + block.GuardBreak
				setBlocking(state, false)
				state.character:SetAttribute("Guard", "Broken")
				broadcast({ Kind = "GuardBreak", Target = state.character })
				task.delay(block.GuardBreak, function()
					if state.character.Parent then
						state.character:SetAttribute("Guard", nil)
					end
				end)
			end
			state.lastSpend = now
			state.character:SetAttribute("Stamina", state.stamina)
		end
	end
	amount = math.floor(amount + 0.5)
	if amount > 0 then
		state.humanoid:TakeDamage(amount)
	end
	broadcast({ Kind = "Hurt", Target = state.character, Amount = amount, Position = position, Blocked = blocked })
	return amount
end

-- Attacks --------------------------------------------------------------------------------------------------

local function melee(player: Player, state: State, attack, aim: Vector3)
	local now = time()
	local chain = attack.Chain
	state.combo = if now - state.lastSwing > Config.ComboReset then 1 else state.combo % #chain + 1
	state.lastSwing = now
	local combo = state.combo
	broadcast({ Kind = "Swing", Character = state.character, Class = state.class, Combo = combo, Aim = aim })
	task.delay(attack.Windup, function()
		if not alive(state) or states[player] ~= state then
			return
		end
		local root = state.root
		local flat = Vector3.new(aim.X, 0, aim.Z)
		local look = if flat.Magnitude > 0.1 then flat.Unit else root.CFrame.LookVector
		-- the box rises from the feet: it reaches floating enemies (wraiths hover a few studs up)
		local base = root.Position + Vector3.new(0, attack.Height / 2 - 3, 0)
		local frame = CFrame.lookAt(base, base + look) * CFrame.new(0, 0, -attack.Range / 2)
		local parts = workspace:GetPartBoundsInBox(frame, Vector3.new(attack.Width, attack.Height, attack.Range), overlapParams())
		for _, model in enemiesIn(parts) do
			local damage = chain[combo]
			local crit = false
			if attack.BackstabMultiplier then
				local enemyLook = model:GetPivot().LookVector
				if Vector3.new(enemyLook.X, 0, enemyLook.Z).Unit:Dot(look) > 0.5 then -- both face the same way
					damage *= attack.BackstabMultiplier
					crit = true
				end
			end
			local at = model:GetPivot().Position
			CombatService.DamageEnemy(model, damage, player, at, crit or combo == #chain)
			knock(model, look, attack.Knockback[combo] or 0)
		end
	end)
end

local function bolt(player: Player, state: State, attack, aim: Vector3)
	boltId += 1
	local id = boltId
	local head = state.character:FindFirstChild("Head") :: BasePart?
	local origin = (if head then head.Position else state.root.Position + Vector3.new(0, 1.5, 0)) + aim * 2
	broadcast({ Kind = "Bolt", Id = id, Character = state.character, Origin = origin, Dir = aim, Speed = attack.Speed, Range = attack.Range })
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = playerCharacters()
	-- point blank: a spherecast that starts inside an enemy never reports it, so check the muzzle first
	local overlap = OverlapParams.new()
	overlap.FilterType = Enum.RaycastFilterType.Exclude
	overlap.FilterDescendantsInstances = playerCharacters()
	local muzzle = origin - aim * 1.5
	for _, part in workspace:GetPartBoundsInRadius(muzzle, attack.Radius + 1.5, overlap) do
		local model = enemyOf(part)
		if model then
			CombatService.DamageEnemy(model, attack.Damage, player, muzzle, false)
			knock(model, aim, attack.Knockback)
			broadcast({ Kind = "BoltEnd", Id = id, Position = muzzle })
			return
		end
	end
	local travelled, position = 0, origin - aim * 2
	local connection
	connection = RunService.Heartbeat:Connect(function(dt)
		local step = math.min(attack.Speed * dt, attack.Range - travelled)
		local result = workspace:Spherecast(position, attack.Radius, aim * step, params)
		if result then
			connection:Disconnect()
			local model = enemyOf(result.Instance :: BasePart)
			if model then
				CombatService.DamageEnemy(model, attack.Damage, player, result.Position, false)
				knock(model, aim, attack.Knockback)
			end
			broadcast({ Kind = "BoltEnd", Id = id, Position = result.Position })
			return
		end
		position += aim * step
		travelled += step
		if travelled >= attack.Range then
			connection:Disconnect()
			broadcast({ Kind = "BoltEnd", Id = id, Position = position })
		end
	end)
end

local function nova(player: Player, state: State, ability)
	broadcast({ Kind = "Nova", Character = state.character, Position = state.root.Position, Radius = ability.Radius })
	task.delay(ability.Windup, function()
		if not alive(state) then
			return
		end
		local center = state.root.Position
		for _, model in enemiesIn(workspace:GetPartBoundsInRadius(center, ability.Radius, overlapParams())) do
			local at = model:GetPivot().Position
			CombatService.DamageEnemy(model, ability.Damage, player, at, false)
			knock(model, at - center, ability.Knockback)
		end
	end)
end

local function onAction(player: Player, payload)
	if type(payload) ~= "table" or type(payload.Action) ~= "string" then
		return
	end
	local state = states[player]
	if not alive(state) then
		return
	end
	local stats = Config.Classes[state.class]
	local now = time()
	local action = payload.Action

	if action == "Attack" then
		local attack = stats.Attack
		local aim = checkAim(state, payload.Aim)
		if not aim or now < state.attackReady or state.blocking then
			return
		end
		if not spend(state, attack.Stamina or 0, attack.Mana or 0) then
			return
		end
		state.attackReady = now + attack.Cooldown
		if attack.Kind == "Melee" then
			melee(player, state, attack, aim)
		elseif attack.Kind == "Bolt" then
			task.delay(attack.Windup, function()
				if alive(state) then
					bolt(player, state, attack, aim)
				end
			end)
		end
	elseif action == "Ability" then
		local ability = stats.Ability
		if ability.Kind == "Block" then
			if now >= state.guardBrokenUntil and state.stamina > 0 then
				setBlocking(state, true)
			end
		elseif now >= state.abilityReady and spend(state, ability.Stamina or 0, ability.Mana or 0) then
			state.abilityReady = now + ability.Cooldown
			if ability.Kind == "Nova" then
				nova(player, state, ability)
			elseif ability.Kind == "Dodge" then
				-- the owning client moves its own character (it has network ownership); the server grants i-frames
				state.iframesUntil = now + ability.IFrames
				broadcast({ Kind = "Dodge", Character = state.character })
			end
		end
	elseif action == "AbilityEnd" then
		setBlocking(state, false)
	end
end

-- Regen and dummy healing, every Config.Tick seconds.
local function tick()
	local now = time()
	for _, state in states do
		if alive(state) then
			local stats = Config.Classes[state.class]
			if now - state.lastSpend >= Config.RegenDelay and not state.blocking then
				if state.stamina < stats.Stamina then
					state.stamina = math.min(stats.Stamina, state.stamina + Config.StaminaRegen * Config.Tick)
					state.character:SetAttribute("Stamina", math.floor(state.stamina * 10 + 0.5) / 10)
				end
				if state.mana < state.maxMana then
					state.mana = math.min(state.maxMana, state.mana + Config.ManaRegen * Config.Tick)
					state.character:SetAttribute("Mana", math.floor(state.mana * 10 + 0.5) / 10)
				end
			end
		end
	end
	for model, info in dummies do
		if not model.Parent then
			dummies[model] = nil
		elseif not info.broken and now - info.lastHit >= Config.Dummy.HealAfter then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			if humanoid and humanoid.Health < humanoid.MaxHealth then
				humanoid.Health = humanoid.MaxHealth
			end
		end
	end
end

local function setupDummy(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.MaxHealth = Config.Dummy.Health
		humanoid.Health = Config.Dummy.Health
		humanoid.BreakJointsOnDeath = false
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Dead, false)
	end
	if not CollectionService:HasTag(model, Config.EnemyTag) then
		model:AddTag(Config.EnemyTag)
	end
	dummies[model] = { lastHit = 0, counterReady = 0, broken = false }
end

function CombatService.Start()
	event = Net.Get("CombatEvent")
	Net.Get("CombatAction"):Connect(onAction)

	for _, model in CollectionService:GetTagged(Config.Dummy.Tag) do
		setupDummy(model)
	end
	CollectionService:GetInstanceAddedSignal(Config.Dummy.Tag):Connect(setupDummy)

	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character)
			onCharacter(player, character)
		end)
		-- gear changed (GearService): re-apply the pools, keeping the health share
		for _, attribute in { Config.Gear.Health, Config.Gear.Mana } do
			player:GetAttributeChangedSignal(attribute):Connect(function()
				local state = states[player]
				if alive(state) then
					applyClass(state)
				end
			end)
		end
		if player.Character then
			task.spawn(onCharacter, player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		states[player] = nil
	end)

	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc >= Config.Tick then
			acc = 0
			tick()
		end
	end)
end

return CombatService
=======
--[[
	CombatService - the server half of the combat core (CombatConfig has the rules and numbers).

	The client sends CombatAction { Action = "Attack" | "Ability" | "AbilityEnd", Aim = Vector3 }. The server
	checks alive / cooldown / cost, resolves every hit from its own copy of the world and tells all clients what
	happened on CombatEvent (one table per Fire):
	  { Kind = "Swing",  Character, Class, Combo, Aim }             a melee swing started (others draw the slash)
	  { Kind = "Bolt",   Id, Character, Origin, Dir, Speed, Range } a wizard bolt left the hand
	  { Kind = "BoltEnd", Id, Position }                            it hit something or ran out
	  { Kind = "Nova",   Character, Position, Radius }
	  { Kind = "Dodge",  Character }
	  { Kind = "Hit",    Target, Amount, Position, Crit, Attacker } an enemy took damage
	  { Kind = "Hurt",   Target, Amount, Position, Blocked }        a player took damage
	  { Kind = "Dodged", Target, Position }                         a hit passed through dodge i-frames
	  { Kind = "GuardBreak", Target }
	  { Kind = "Windup", Target, Time }                             an enemy is about to strike (telegraph)

	API for other systems (enemies, traps, the dungeon):
	  CombatService.Broadcast(payload)                                      send a CombatEvent to every client
	  CombatService.DamagePlayer(player, amount, fromPosition?) -> number   damage after block / dodge
	  CombatService.DamageEnemy(model, amount, attacker?, position?)        hurt a tagged enemy
	  CombatService.ClassOf(character) -> string
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)

local CombatService = {}

type State = {
	player: Player,
	character: Model,
	humanoid: Humanoid,
	root: BasePart,
	class: string,
	stamina: number,
	mana: number,
	maxMana: number, -- the class pool + gear (GearService's GearMana; only for a class with a mana pool)
	lastSpend: number,
	attackReady: number, -- time() when the next attack is allowed
	abilityReady: number,
	combo: number,
	lastSwing: number,
	blocking: boolean,
	guardBrokenUntil: number,
	iframesUntil: number,
	walkSpeed: number,
}

local states: { [Player]: State } = {}
local event -- CombatEvent bridge
local boltId = 0

local function broadcast(payload)
	event:Fire(Net.All(), payload)
end

-- Other systems send combat feedback (e.g. an enemy's { Kind = "Windup", Target, Time } telegraph) through here.
function CombatService.Broadcast(payload)
	broadcast(payload)
end

function CombatService.ClassOf(character: Model): string
	local class = character:GetAttribute(Config.ClassAttribute)
	return if type(class) == "string" and Config.Classes[class] then class else Config.DefaultClass
end

-- A gear bonus GearService mirrors on the player (GearConfig.Attributes: GearHealth / GearMana / GearDamage).
local function gear(player: Player, attribute: string): number
	local value = player:GetAttribute(attribute)
	return if type(value) == "number" then value else 0
end

-- Pools and attributes for the character's class plus its gear. Keeps the health share when either changes mid-life.
local function applyClass(state: State)
	local class = CombatService.ClassOf(state.character)
	local stats = Config.Classes[class]
	local humanoid = state.humanoid
	local share = if humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 1
	local maxHealth = math.max(1, stats.Health + gear(state.player, Config.Gear.Health))
	state.class = class
	state.maxMana = if stats.Mana > 0 then stats.Mana + gear(state.player, Config.Gear.Mana) else 0
	humanoid.MaxHealth = maxHealth
	humanoid.Health = maxHealth * share
	state.stamina = math.min(state.stamina, stats.Stamina)
	state.mana = math.min(state.mana, state.maxMana)
	local c = state.character
	c:SetAttribute("Class", class)
	c:SetAttribute("MaxStamina", stats.Stamina)
	c:SetAttribute("MaxMana", state.maxMana)
	c:SetAttribute("Stamina", state.stamina)
	c:SetAttribute("Mana", state.mana)
end

local function setBlocking(state: State, on: boolean)
	if state.blocking == on then
		return
	end
	state.blocking = on
	state.character:SetAttribute("Blocking", on)
	local block = Config.Classes.Ironbound.Ability
	state.humanoid.WalkSpeed = if on then block.WalkSpeed else state.walkSpeed
end

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	local root = character:WaitForChild("HumanoidRootPart", 10) :: BasePart?
	if not humanoid or not root or character.Parent == nil then
		return
	end
	local stats = Config.Classes[CombatService.ClassOf(character)]
	local state: State = {
		player = player,
		character = character,
		humanoid = humanoid,
		root = root,
		class = "",
		stamina = stats.Stamina,
		mana = math.huge, -- applyClass clamps it to the full pool (class + gear)
		maxMana = 0,
		lastSpend = 0,
		attackReady = 0,
		abilityReady = 0,
		combo = 0,
		lastSwing = 0,
		blocking = false,
		guardBrokenUntil = 0,
		iframesUntil = 0,
		walkSpeed = humanoid.WalkSpeed,
	}
	humanoid.Health = humanoid.MaxHealth
	states[player] = state
	applyClass(state)
	humanoid.Health = humanoid.MaxHealth
	character:GetAttributeChangedSignal(Config.ClassAttribute):Connect(function()
		if states[player] == state then
			-- a new class starts with full pools (a Wizard switched from Ironbound would otherwise start on 0 mana)
			setBlocking(state, false)
			state.stamina, state.mana = math.huge, math.huge
			applyClass(state)
		end
	end)
	humanoid.Died:Once(function()
		if states[player] == state then
			states[player] = nil
		end
	end)
end

local function alive(state: State?): boolean
	return state ~= nil and state.humanoid.Health > 0 and state.character.Parent ~= nil
end

local function spend(state: State, stamina: number, mana: number): boolean
	if state.stamina < stamina or state.mana < mana then
		return false
	end
	state.stamina -= stamina
	state.mana -= mana
	state.lastSpend = time()
	state.character:SetAttribute("Stamina", state.stamina)
	state.character:SetAttribute("Mana", state.mana)
	return true
end

-- The aim the server accepts: a finite unit vector, flattened to the character's yaw for melee boxes.
local function checkAim(state: State, aim: any): Vector3?
	if typeof(aim) ~= "Vector3" or aim ~= aim or aim.Magnitude < 0.5 or aim.Magnitude > 1.5 then
		return nil
	end
	aim = aim.Unit
	local facing = state.root.CFrame.LookVector
	local flat = Vector3.new(aim.X, 0, aim.Z)
	if flat.Magnitude > 0.1 then
		local angle = math.deg(math.acos(math.clamp(flat.Unit:Dot(Vector3.new(facing.X, 0, facing.Z).Unit), -1, 1)))
		if angle > Config.MaxAimAngle then
			return nil
		end
	end
	return aim
end

-- The enemy Model a part belongs to (tagged, with a living Humanoid), or nil.
local function enemyOf(part: BasePart): Model?
	local model = part:FindFirstAncestorWhichIsA("Model")
	while model do
		if CollectionService:HasTag(model, Config.EnemyTag) then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			return if humanoid and humanoid.Health > 0 then model else nil
		end
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return nil
end

local function enemiesIn(parts: { BasePart }): { Model }
	local found, list = {}, {}
	for _, part in parts do
		local model = enemyOf(part)
		if model and not found[model] then
			found[model] = true
			table.insert(list, model)
		end
	end
	return list
end

local function playerCharacters(): { Instance }
	local list = {}
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(list, p.Character)
		end
	end
	return list
end

local function overlapParams(): OverlapParams
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = playerCharacters()
	return params
end

local function knock(model: Model, direction: Vector3, speed: number)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if speed <= 0 or not root or root.Anchored then
		return
	end
	local flat = Vector3.new(direction.X, 0, direction.Z)
	if flat.Magnitude < 0.01 then
		return
	end
	root:ApplyImpulse((flat.Unit * speed + Vector3.new(0, speed * 0.25, 0)) * root.AssemblyMass)
end

-- Dummy bookkeeping (CombatConfig.Dummy): never dies, stands back up, strikes back.
local dummies: { [Model]: { lastHit: number, counterReady: number, broken: boolean, hit: AnimationTrack? } } = {}

local function dummyCounter(model: Model)
	local d = Config.Dummy.Counter
	local info = dummies[model]
	if not info or info.broken or time() < info.counterReady then
		return
	end
	info.counterReady = time() + d.Cooldown + d.Windup
	broadcast({ Kind = "Windup", Target = model, Time = d.Windup })
	task.delay(d.Windup, function()
		if not model.Parent or info.broken then
			return
		end
		local origin = model:GetPivot().Position
		for _, p in Players:GetPlayers() do
			local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root and (Vector3.new(root.Position.X, origin.Y, root.Position.Z) - origin).Magnitude <= d.Range then
				CombatService.DamagePlayer(p, d.Damage, origin)
			end
		end
	end)
end

local function hurtDummy(model: Model, humanoid: Humanoid, amount: number)
	local info = dummies[model]
	if not info then
		info = { lastHit = 0, counterReady = 0, broken = false }
		dummies[model] = info
	end
	if info.broken then
		return
	end
	info.lastHit = time()
	if info.hit then
		info.hit:Play(0.05) -- the flinch restarts on every hit
	end
	humanoid.Health = math.max(humanoid.Health - amount, 1)
	if humanoid.Health <= 1 then
		info.broken = true
		model:SetAttribute("Broken", true)
		task.delay(Config.Dummy.ResetAfter, function()
			info.broken = false
			model:SetAttribute("Broken", false)
			humanoid.Health = humanoid.MaxHealth
		end)
	else
		dummyCounter(model)
	end
end

function CombatService.DamageEnemy(model: Model, amount: number, attacker: Player?, position: Vector3?, crit: boolean?)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or amount <= 0 then
		return
	end
	if attacker then
		amount *= 1 + gear(attacker, Config.Gear.Damage) -- the attacker's gear (GearDamage = +share)
		model:SetAttribute("LastAttacker", attacker.UserId) -- EnemyService credits the kill / aggroes on it
	end
	amount = math.floor(amount + 0.5)
	if CollectionService:HasTag(model, Config.Dummy.Tag) then
		hurtDummy(model, humanoid, amount)
	else
		humanoid:TakeDamage(amount)
	end
	broadcast({
		Kind = "Hit",
		Target = model,
		Amount = amount,
		Position = position or model:GetPivot().Position,
		Crit = crit == true,
		Attacker = attacker,
	})
end

function CombatService.DamagePlayer(player: Player, amount: number, fromPosition: Vector3?): number
	local state = states[player]
	if not alive(state) or amount <= 0 then
		return 0
	end
	local now = time()
	local position = state.root.Position
	if now < state.iframesUntil then
		broadcast({ Kind = "Dodged", Target = state.character, Position = position })
		return 0
	end
	local blocked = false
	if state.blocking and fromPosition then
		local block = Config.Classes.Ironbound.Ability
		local toSource = fromPosition - position
		local flat = Vector3.new(toSource.X, 0, toSource.Z)
		local look = state.root.CFrame.LookVector
		local frontal = flat.Magnitude < 0.01
			or math.deg(math.acos(math.clamp(flat.Unit:Dot(Vector3.new(look.X, 0, look.Z).Unit), -1, 1)))
				<= block.FrontAngle / 2
		if frontal then
			local stopped = amount * block.BlockReduction
			local cost = stopped * block.StaminaPerDamage
			if state.stamina >= cost then
				state.stamina -= cost
				amount -= stopped
				blocked = true
			else
				-- not enough stamina: the guard breaks and the rest of the hit lands
				amount -= stopped * (state.stamina / cost)
				state.stamina = 0
				state.guardBrokenUntil = now + block.GuardBreak
				setBlocking(state, false)
				state.character:SetAttribute("Guard", "Broken")
				broadcast({ Kind = "GuardBreak", Target = state.character })
				task.delay(block.GuardBreak, function()
					if state.character.Parent then
						state.character:SetAttribute("Guard", nil)
					end
				end)
			end
			state.lastSpend = now
			state.character:SetAttribute("Stamina", state.stamina)
		end
	end
	amount = math.floor(amount + 0.5)
	if amount > 0 then
		state.humanoid:TakeDamage(amount)
	end
	broadcast({ Kind = "Hurt", Target = state.character, Amount = amount, Position = position, Blocked = blocked })
	return amount
end

-- Attacks --------------------------------------------------------------------------------------------------

local function melee(player: Player, state: State, attack, aim: Vector3)
	local now = time()
	local chain = attack.Chain
	state.combo = if now - state.lastSwing > Config.ComboReset then 1 else state.combo % #chain + 1
	state.lastSwing = now
	local combo = state.combo
	broadcast({ Kind = "Swing", Character = state.character, Class = state.class, Combo = combo, Aim = aim })
	task.delay(attack.Windup, function()
		if not alive(state) or states[player] ~= state then
			return
		end
		local root = state.root
		local flat = Vector3.new(aim.X, 0, aim.Z)
		local look = if flat.Magnitude > 0.1 then flat.Unit else root.CFrame.LookVector
		-- the box rises from the feet: it reaches floating enemies (wraiths hover a few studs up)
		local base = root.Position + Vector3.new(0, attack.Height / 2 - 3, 0)
		local frame = CFrame.lookAt(base, base + look) * CFrame.new(0, 0, -attack.Range / 2)
		local parts = workspace:GetPartBoundsInBox(frame, Vector3.new(attack.Width, attack.Height, attack.Range), overlapParams())
		for _, model in enemiesIn(parts) do
			local damage = chain[combo]
			local crit = false
			if attack.BackstabMultiplier then
				local enemyLook = model:GetPivot().LookVector
				if Vector3.new(enemyLook.X, 0, enemyLook.Z).Unit:Dot(look) > 0.5 then -- both face the same way
					damage *= attack.BackstabMultiplier
					crit = true
				end
			end
			local at = model:GetPivot().Position
			CombatService.DamageEnemy(model, damage, player, at, crit or combo == #chain)
			knock(model, look, attack.Knockback[combo] or 0)
		end
	end)
end

local function bolt(player: Player, state: State, attack, aim: Vector3)
	boltId += 1
	local id = boltId
	local head = state.character:FindFirstChild("Head") :: BasePart?
	local origin = (if head then head.Position else state.root.Position + Vector3.new(0, 1.5, 0)) + aim * 2
	broadcast({ Kind = "Bolt", Id = id, Character = state.character, Origin = origin, Dir = aim, Speed = attack.Speed, Range = attack.Range })
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = playerCharacters()
	-- point blank: a spherecast that starts inside an enemy never reports it, so check the muzzle first
	local overlap = OverlapParams.new()
	overlap.FilterType = Enum.RaycastFilterType.Exclude
	overlap.FilterDescendantsInstances = playerCharacters()
	local muzzle = origin - aim * 1.5
	for _, part in workspace:GetPartBoundsInRadius(muzzle, attack.Radius + 1.5, overlap) do
		local model = enemyOf(part)
		if model then
			CombatService.DamageEnemy(model, attack.Damage, player, muzzle, false)
			knock(model, aim, attack.Knockback)
			broadcast({ Kind = "BoltEnd", Id = id, Position = muzzle })
			return
		end
	end
	local travelled, position = 0, origin - aim * 2
	local connection
	connection = RunService.Heartbeat:Connect(function(dt)
		local step = math.min(attack.Speed * dt, attack.Range - travelled)
		local result = workspace:Spherecast(position, attack.Radius, aim * step, params)
		if result then
			connection:Disconnect()
			local model = enemyOf(result.Instance :: BasePart)
			if model then
				CombatService.DamageEnemy(model, attack.Damage, player, result.Position, false)
				knock(model, aim, attack.Knockback)
			end
			broadcast({ Kind = "BoltEnd", Id = id, Position = result.Position })
			return
		end
		position += aim * step
		travelled += step
		if travelled >= attack.Range then
			connection:Disconnect()
			broadcast({ Kind = "BoltEnd", Id = id, Position = position })
		end
	end)
end

local function nova(player: Player, state: State, ability)
	broadcast({ Kind = "Nova", Character = state.character, Position = state.root.Position, Radius = ability.Radius })
	task.delay(ability.Windup, function()
		if not alive(state) then
			return
		end
		local center = state.root.Position
		for _, model in enemiesIn(workspace:GetPartBoundsInRadius(center, ability.Radius, overlapParams())) do
			local at = model:GetPivot().Position
			CombatService.DamageEnemy(model, ability.Damage, player, at, false)
			knock(model, at - center, ability.Knockback)
		end
	end)
end

local function onAction(player: Player, payload)
	if type(payload) ~= "table" or type(payload.Action) ~= "string" then
		return
	end
	local state = states[player]
	if not alive(state) then
		return
	end
	local stats = Config.Classes[state.class]
	local now = time()
	local action = payload.Action

	if action == "Attack" then
		local attack = stats.Attack
		local aim = checkAim(state, payload.Aim)
		if not aim or now < state.attackReady or state.blocking then
			return
		end
		if not spend(state, attack.Stamina or 0, attack.Mana or 0) then
			return
		end
		state.attackReady = now + attack.Cooldown
		if attack.Kind == "Melee" then
			melee(player, state, attack, aim)
		elseif attack.Kind == "Bolt" then
			task.delay(attack.Windup, function()
				if alive(state) then
					bolt(player, state, attack, aim)
				end
			end)
		end
	elseif action == "Ability" then
		local ability = stats.Ability
		if ability.Kind == "Block" then
			if now >= state.guardBrokenUntil and state.stamina > 0 then
				setBlocking(state, true)
			end
		elseif now >= state.abilityReady and spend(state, ability.Stamina or 0, ability.Mana or 0) then
			state.abilityReady = now + ability.Cooldown
			if ability.Kind == "Nova" then
				nova(player, state, ability)
			elseif ability.Kind == "Dodge" then
				-- the owning client moves its own character (it has network ownership); the server grants i-frames
				state.iframesUntil = now + ability.IFrames
				broadcast({ Kind = "Dodge", Character = state.character })
			end
		end
	elseif action == "AbilityEnd" then
		setBlocking(state, false)
	end
end

-- Regen and dummy healing, every Config.Tick seconds.
local function tick()
	local now = time()
	for _, state in states do
		if alive(state) then
			local stats = Config.Classes[state.class]
			if now - state.lastSpend >= Config.RegenDelay and not state.blocking then
				if state.stamina < stats.Stamina then
					state.stamina = math.min(stats.Stamina, state.stamina + Config.StaminaRegen * Config.Tick)
					state.character:SetAttribute("Stamina", math.floor(state.stamina * 10 + 0.5) / 10)
				end
				if state.mana < state.maxMana then
					state.mana = math.min(state.maxMana, state.mana + Config.ManaRegen * Config.Tick)
					state.character:SetAttribute("Mana", math.floor(state.mana * 10 + 0.5) / 10)
				end
			end
		end
	end
	for model, info in dummies do
		if not model.Parent then
			dummies[model] = nil
		elseif not info.broken and now - info.lastHit >= Config.Dummy.HealAfter then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			if humanoid and humanoid.Health < humanoid.MaxHealth then
				humanoid.Health = humanoid.MaxHealth
			end
		end
	end
end

-- A rigged dummy (Motor6Ds) sways on its idle loop and gets a flinch track; the old block dummy has neither.
local function dummyTracks(model: Model, humanoid: Humanoid?): AnimationTrack?
	local ids = Config.Dummy.Animations
	if not humanoid or not ids or not model:FindFirstChildWhichIsA("Motor6D", true) then
		return nil
	end
	local animator = humanoid:FindFirstChildOfClass("Animator") or Instance.new("Animator")
	animator.Parent = humanoid
	local function load(id: number, priority: Enum.AnimationPriority, looped: boolean): AnimationTrack
		local animation = Instance.new("Animation")
		animation.AnimationId = "rbxassetid://" .. id
		local track = animator:LoadAnimation(animation)
		track.Priority = priority
		track.Looped = looped
		return track
	end
	load(ids.idle, Enum.AnimationPriority.Idle, true):Play()
	return load(ids.hit, Enum.AnimationPriority.Action, false)
end

local function setupDummy(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.MaxHealth = Config.Dummy.Health
		humanoid.Health = Config.Dummy.Health
		humanoid.BreakJointsOnDeath = false
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Dead, false)
	end
	if not CollectionService:HasTag(model, Config.EnemyTag) then
		model:AddTag(Config.EnemyTag)
	end
	dummies[model] = { lastHit = 0, counterReady = 0, broken = false, hit = dummyTracks(model, humanoid) }
end

function CombatService.Start()
	event = Net.Get("CombatEvent")
	Net.Get("CombatAction"):Connect(onAction)

	for _, model in CollectionService:GetTagged(Config.Dummy.Tag) do
		setupDummy(model)
	end
	CollectionService:GetInstanceAddedSignal(Config.Dummy.Tag):Connect(setupDummy)

	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character)
			onCharacter(player, character)
		end)
		-- gear changed (GearService): re-apply the pools, keeping the health share
		for _, attribute in { Config.Gear.Health, Config.Gear.Mana } do
			player:GetAttributeChangedSignal(attribute):Connect(function()
				local state = states[player]
				if alive(state) then
					applyClass(state)
				end
			end)
		end
		if player.Character then
			task.spawn(onCharacter, player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		states[player] = nil
	end)

	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc >= Config.Tick then
			acc = 0
			tick()
		end
	end)
end

return CombatService
>>>>>>> C:/Users/Chandler/Corex/df3_export/p800/m/theirs.luau
