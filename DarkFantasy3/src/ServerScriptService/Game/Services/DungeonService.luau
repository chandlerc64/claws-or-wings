--[[
	DungeonService - dungeon runs through the village DungeonGate (plan items 5 and 9). Rules, numbers and the room
	catalogues: DungeonConfig (one entry per kit in DungeonConfig.Kits: the Sunken Crypt, the Drowned Ossuary).

	Kits: at start each kit's placed source (geometry MeshParts, invisible colliders, practical lights) is cut into
	16-stud cells; every room entry (and variant) remembers its pieces relative to its anchor cell. A run is clones
	of the kit's own pieces, rotated in quarter turns.

	Layout: a seeded random walk on a grid (Layout.Generate): Descent -> MainRooms of the kit's weighted rooms (every
	spare port gets a Side room: shrine / tomb) -> Sanctum. Port meets port; no cell is used twice.

	Entry: each kit's Entry.Portal is routed here. A kit with Entry.Unlock opens once the player (or anyone in their
	party) has cleared that kit; clears are saved in data[DungeonConfig.Progress.Field].

	Runs: Run objects in Workspace.DungeonRuns/Run_<id>, each in its own area slot (DungeonConfig.Area). Players are
	moved with PortalService (fade) to per-player arrival pads; the stair top has a "Climb out" pad back to the gate.
	Membership is checked every CheckEvery: a member who died, left the game or is outside the area for EmptyGrace
	is out of the run. A run with no members left is destroyed (enemies removed through EnemyService.Remove).

	Bridge DungeonEvent (server -> client, DungeonController):
	  { Kind = "Gather", Seconds, Count }                      waiting at the gate for the party
	  { Kind = "Start", Kit, Name, Lost, Rooms, Players, Seed }   landed in a fresh layout
	  { Kind = "Boss", Name }                                  walked into the Sanctum
	  { Kind = "Cleared", Title, Gold, Items, Pending, Kills, Seconds, ReturnIn }   the boss died
	  { Kind = "Left" }                                        out of a run that is still going (died / climbed out)

	API (server):
	  DungeonService.Enter(player, kit?)           what a gate entry does (unlock check -> gather -> start or join)
	  DungeonService.RunOf(player) -> Run?
	  DungeonService.Runs() -> { Run }
	  DungeonService.StartRun(players, seed?, kit?) -> Run?   admin / tests: build a run now
	  DungeonService.Layout.Generate(seed, kit?) -> placements?   pure, for tests
	  DungeonService.Unlocked(player, kit) -> boolean
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.DungeonConfig)
local TutorialConfig = require(ReplicatedStorage.Shared.Config.TutorialConfig)
local EnemyConfig = require(ReplicatedStorage.Shared.Config.EnemyConfig)
local PortalConfig = require(ReplicatedStorage.Shared.Config.PortalConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local GearConfig = require(ReplicatedStorage.Shared.Config.GearConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local EnemyService = require(script.Parent.EnemyService)
local InventoryService = require(script.Parent.InventoryService)
local CombatService = require(script.Parent.CombatService)
local NotifyService = require(script.Parent.NotifyService)
local PortalService = require(script.Parent.PortalService)
local TutorialService = require(script.Parent.TutorialService)
local DataService = require(script.Parent.DataService)

local DungeonService = {}

local event -- DungeonEvent bridge

-- A kit's settings: its own table, falling back to the shared top level of DungeonConfig.
local cfgCache = {}
local function kitCfg(name: string?)
	local kitName = name or Config.DefaultKit
	local cached = cfgCache[kitName]
	if not cached then
		local own = Config.Kits[kitName]
		assert(own, `[DungeonService] no DungeonConfig.Kits.{kitName}`)
		cached = setmetatable({ Kit = kitName }, {
			__index = function(_, k)
				local v = own[k]
				if v == nil then
					return Config[k]
				end
				return v
			end,
		})
		cfgCache[kitName] = cached
	end
	return cached
end

-- Grid directions -----------------------------------------------------------------------------------------------

local ORDER = { "E", "N", "W", "S" } -- a quarter turn (CFrame.Angles(0, pi/2, 0)) takes each to the next
local INDEX = { E = 1, N = 2, W = 3, S = 4 }
local STEP = { E = { 1, 0 }, N = { 0, 1 }, W = { -1, 0 }, S = { 0, -1 } }

local function turn(dir: string, q: number): string
	return ORDER[(INDEX[dir] - 1 + q) % 4 + 1]
end

local function opposite(dir: string): string
	return turn(dir, 2)
end

local function turnOffset(di: number, dj: number, q: number): (number, number)
	for _ = 1, q % 4 do
		di, dj = -dj, di
	end
	return di, dj
end

local function key(i: number, j: number): string
	return i .. "," .. j
end

-- Cell (i, j) centre in a frame whose (0, 0) cell starts at `origin` (floor level): x 16i..16i+16, z -16(j+1)..-16j.
local function cellCentre(origin: Vector3, i: number, j: number, cell: number): Vector3
	return origin + Vector3.new(cell * i + cell / 2, 0, -cell * j - cell / 2)
end

-- Kits: each placed source cut into rooms ---------------------------------------------------------------------

-- kits[kitName][roomName] = { variants = { { items = { { source, cf } } } }, cells, ports }
local kits: { [string]: any } = {}

local function buildKit(cfg): boolean
	local source = workspace:FindFirstChild(cfg.Source.Folder)
	if not source then
		warn(`[DungeonService] no Workspace.{cfg.Source.Folder}: {cfg.Kit} runs are off`)
		return false
	end
	local CELL = cfg.Source.Cell
	local function cellOf(localPos: Vector3): (number, number)
		return math.floor(localPos.X / CELL), math.floor(-localPos.Z / CELL)
	end
	local kit = {}
	local origin = cfg.Source.Origin
	-- bucket every piece by the cell its centre is in
	local byCell: { [string]: { { part: BasePart, collider: boolean } } } = {}
	local function add(part: BasePart, collider: boolean)
		local i, j = cellOf(part.Position - origin)
		local k = key(i, j)
		byCell[k] = byCell[k] or {}
		table.insert(byCell[k], { part = part, collider = collider })
	end
	for _, folderName in { "Geometry", "Colliders", "Lights" } do
		local folder = source:FindFirstChild(folderName)
		if folder then
			for _, d in folder:GetDescendants() do
				if d:IsA("BasePart") then
					add(d, folderName == "Colliders")
				end
			end
		end
	end
	local total = 0
	for name, room in cfg.Rooms do
		local entry = { cells = {}, ports = {}, variants = {} }
		local anchor = room.Cells[1]
		for _, c in room.Cells do
			table.insert(entry.cells, { c[1] - anchor[1], c[2] - anchor[2] })
		end
		for _, p in room.Ports do
			local c = room.Cells[p[1]]
			table.insert(entry.ports, { c[1] - anchor[1], c[2] - anchor[2], p[2] })
		end
		local cellSets = { room.Cells }
		for _, v in room.Variants or {} do
			table.insert(cellSets, v)
		end
		for _, cells in cellSets do
			-- a variant lists only its anchor cell(s); the shape is the main entry's (offsets from the anchor)
			local a = cells[1]
			local anchorCF = CFrame.new(cellCentre(origin, a[1], a[2], CELL))
			local items = {}
			for _, offset in entry.cells do
				for _, piece in byCell[key(a[1] + offset[1], a[2] + offset[2])] or {} do
					table.insert(items, { source = piece.part, collider = piece.collider, cf = anchorCF:ToObjectSpace(piece.part.CFrame) })
				end
			end
			total += #items
			table.insert(entry.variants, { items = items })
		end
		for v, variant in entry.variants do
			if #variant.items == 0 then
				warn(`[DungeonService] {cfg.Kit}.{name} variant {v}: no pieces in its source cells`)
			end
		end
		kit[name] = entry
	end
	kits[cfg.Kit] = kit
	print(`[DungeonService] kit {cfg.Kit}: {total} pieces cut into rooms`)
	return true
end

-- Layout ---------------------------------------------------------------------------------------------------------

local Layout = {}
DungeonService.Layout = Layout

-- Cells and ports of `room` (a kit's Rooms entry) turned q quarter turns with its anchor at (I, J).
local function shape(entry, q: number, I: number, J: number)
	local anchor = entry.Cells[1]
	local cells, ports = {}, {}
	for _, c in entry.Cells do
		local di, dj = turnOffset(c[1] - anchor[1], c[2] - anchor[2], q)
		table.insert(cells, { I + di, J + dj })
	end
	for _, p in entry.Ports do
		local c = entry.Cells[p[1]]
		local di, dj = turnOffset(c[1] - anchor[1], c[2] - anchor[2], q)
		table.insert(ports, { I + di, J + dj, turn(p[2], q) })
	end
	return cells, ports
end

local function free(used, cells): boolean
	for _, c in cells do
		if used[key(c[1], c[2])] then
			return false
		end
	end
	return true
end

local function mark(used, cells)
	for _, c in cells do
		used[key(c[1], c[2])] = true
	end
end

local function shuffled(rng: Random, list)
	local out = table.clone(list)
	for i = #out, 2, -1 do
		local j = rng:NextInteger(1, i)
		out[i], out[j] = out[j], out[i]
	end
	return out
end

local function sortedNames(rooms, keep): { string }
	local names = {}
	for name, room in rooms do
		if keep(room) then
			table.insert(names, name)
		end
	end
	table.sort(names)
	return names
end

-- Weighted order of the main room types for one pick.
local function mainOrder(rng: Random, rooms): { string }
	local pool = {}
	for _, name in sortedNames(rooms, function(room)
		return room.Weight ~= nil
	end) do
		table.insert(pool, { name = name, w = rooms[name].Weight })
	end
	local order = {}
	while #pool > 0 do
		local total = 0
		for _, p in pool do
			total += p.w
		end
		local r = rng:NextNumber() * total
		for i, p in pool do
			r -= p.w
			if r <= 0 or i == #pool then
				table.insert(order, p.name)
				table.remove(pool, i)
				break
			end
		end
	end
	return order
end

-- One attempt: placements { room, q, at = {I, J}, cells, entry = dir the room was entered from (world) } or nil.
local function attempt(rng: Random, cfg)
	local rooms = cfg.Rooms
	local sides = sortedNames(rooms, function(room)
		return room.Role == "Side"
	end)
	local used = {}
	local placements = {}
	local function place(room: string, q: number, I: number, J: number, entryDir: string?)
		local cells, ports = shape(rooms[room], q, I, J)
		mark(used, cells)
		local variants = rooms[room].Variants
		local p = { room = room, q = q, at = { I, J }, cells = cells, ports = ports, entry = entryDir,
			variant = rng:NextInteger(1, 1 + (if variants then #variants else 0)) }
		table.insert(placements, p)
		return p
	end
	local descent = place("Descent", 0, 0, 0, nil)
	local open = descent.ports[1] -- { i, j, dir }
	local count = rng:NextInteger(cfg.MainRooms.Min, cfg.MainRooms.Max)
	for _ = 1, count do
		local ti, tj = open[1] + STEP[open[3]][1], open[2] + STEP[open[3]][2]
		local need = opposite(open[3]) -- the new room's port that faces back
		local placed = false
		for _, room in mainOrder(rng, rooms) do
			for _, q in shuffled(rng, { 0, 1, 2, 3 }) do
				local cells, ports = shape(rooms[room], q, ti, tj)
				local back
				for _, p in ports do
					if p[3] == need and p[1] == ti and p[2] == tj then
						back = p
					end
				end
				if back and free(used, cells) then
					-- the other ports: one is the way on, every spare must take a Side room (shrine / tomb)
					local others = {}
					for _, p in ports do
						if p ~= back then
							table.insert(others, p)
						end
					end
					for _, exit in shuffled(rng, others) do
						local ni, nj = exit[1] + STEP[exit[3]][1], exit[2] + STEP[exit[3]][2]
						local ok = not used[key(ni, nj)] and not (ni == ti and nj == tj)
						local taken = {} -- cells claimed by side rooms chosen in this try
						local function clear(list)
							for _, c in list do
								local k = key(c[1], c[2])
								if used[k] or taken[k] or (c[1] == ni and c[2] == nj) then
									return false
								end
							end
							for _, c in cells do
								for _, d in list do
									if c[1] == d[1] and c[2] == d[2] then
										return false
									end
								end
							end
							return true
						end
						local chosen = {}
						for _, spare in others do
							if spare ~= exit and ok then
								local si, sj = spare[1] + STEP[spare[3]][1], spare[2] + STEP[spare[3]][2]
								local found = false
								for _, side in shuffled(rng, sides) do
									-- the side room's single port must face back at the spare port
									local sq = (INDEX[opposite(spare[3])] - INDEX[rooms[side].Ports[1][2]]) % 4
									local sCells = shape(rooms[side], sq, si, sj)
									if clear(sCells) then
										for _, c in sCells do
											taken[key(c[1], c[2])] = true
										end
										table.insert(chosen, { side, sq, si, sj, spare[3] })
										found = true
										break
									end
								end
								ok = found
							end
						end
						if ok then
							place(room, q, ti, tj, need)
							for _, s in chosen do
								place(s[1], s[2], s[3], s[4], opposite(s[5]))
							end
							open = exit
							placed = true
							break
						end
					end
				end
				if placed then
					break
				end
			end
			if placed then
				break
			end
		end
		if not placed then
			return nil
		end
	end
	-- the Sanctum: its S port faces back at the last open port
	local ti, tj = open[1] + STEP[open[3]][1], open[2] + STEP[open[3]][2]
	local need = opposite(open[3])
	local q = (INDEX[need] - INDEX.S) % 4
	local cells = shape(rooms.Sanctum, q, ti, tj)
	if not free(used, cells) then
		return nil
	end
	place("Sanctum", q, ti, tj, need)
	return placements
end

-- A layout of `kit` for `seed`, retrying with derived seeds when a walk dead-ends. Returns placements, the seed used.
function Layout.Generate(seed: number, kitName: string?)
	local cfg = kitCfg(kitName)
	for n = 0, cfg.Attempts - 1 do
		local s = seed + n * 7919
		local placements = attempt(Random.new(s), cfg)
		if placements and #placements <= cfg.MaxRooms then
			return placements, s
		end
	end
	return nil, seed
end

-- Runs -----------------------------------------------------------------------------------------------------------

local Run = {}
Run.__index = Run

local runs: { [number]: any } = {} -- [id] = Run
local runOf: { [Player]: any } = {}
local nextId = 0
local slotsUsed: { [number]: boolean } = {}
local root: Folder

local function freeSlot(): number?
	for k = 0, Config.Area.Slots - 1 do
		if not slotsUsed[k] then
			return k
		end
	end
	return nil
end

local function living(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local hrp = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if humanoid and hrp and humanoid.Health > 0 then
		return hrp
	end
	return nil
end

function Run.new(players: { Player }, seed: number?, kitName: string?)
	local cfg = kitCfg(kitName)
	assert(kits[cfg.Kit], `[DungeonService] kit {cfg.Kit} is not built`)
	local slot = freeSlot()
	if not slot then
		return nil
	end
	local placements, used = Layout.Generate(seed or Random.new():NextInteger(1, 2 ^ 30), cfg.Kit)
	if not placements then
		warn(`[DungeonService] no {cfg.Kit} layout found`)
		return nil
	end
	nextId += 1
	local self = setmetatable({}, Run)
	self.id = nextId
	self.cfg = cfg
	self.kitName = cfg.Kit
	self.kit = kits[cfg.Kit]
	self.cell = cfg.Source.Cell
	self.slot = slot
	slotsUsed[slot] = true
	self.seed = used
	self.placements = placements
	self.base = Config.Area.Base + Config.Area.Spacing * slot
	self.members = {} :: { [Player]: number } -- player -> when they joined
	self.party = nil :: string?
	self.kills = 0
	self.cleared = false
	self.bossSeen = {}
	self.started = os.clock()
	self.expectedPlayers = #players -- enemy count and health scale with the group it was built for
	self.folder = Instance.new("Model")
	self.folder.Name = "Run_" .. self.id
	self.folder:SetAttribute("Kit", cfg.Kit)
	self.folder:SetAttribute("Seed", used)
	self.folder:SetAttribute("Rooms", #placements)
	local built, err = pcall(self.build, self)
	if not built then
		self.folder:Destroy()
		slotsUsed[slot] = nil
		error(err)
	end
	runs[self.id] = self
	for _, p in players do
		self:join(p)
	end
	return self
end

-- World CFrame of a placement (anchor cell centre, turned).
function Run:roomCF(p): CFrame
	return CFrame.new(cellCentre(self.base, p.at[1], p.at[2], self.cell)) * CFrame.Angles(0, p.q * math.pi / 2, 0)
end

function Run:build()
	local cfg = self.cfg
	local geometry = Instance.new("Folder")
	geometry.Name = "Geometry"
	geometry.Parent = self.folder
	self.colliders = Instance.new("Folder")
	self.colliders.Name = "Colliders"
	self.colliders.Parent = self.folder
	self.enemyFolder = Instance.new("Folder")
	self.enemyFolder.Name = "Enemies"
	self.enemyFolder.Parent = self.folder
	self.pads = Instance.new("Folder")
	self.pads.Name = "Pads"
	self.pads.Parent = self.folder
	self.folder.Parent = root
	for index, p in self.placements do
		local room = self.kit[p.room]
		local variant = room.variants[math.min(p.variant, #room.variants)] or room.variants[1]
		local cf = self:roomCF(p)
		local model = Instance.new("Model")
		model.Name = string.format("%02d_%s", index, p.room)
		model:SetAttribute("Room", p.room)
		for _, item in variant.items do
			local part = item.source:Clone()
			part.CFrame = cf * item.cf
			if item.collider then
				part.Parent = self.colliders
			else
				part.Parent = model
			end
		end
		model.Parent = geometry -- one room per parent write keeps each insert small
		p.model = model
		task.wait()
	end
	-- arrival pads (one per possible member, spread sideways) and the climb-out pad, in the Descent's frame
	local descent = self.placements[1]
	local dcf = self:roomCF(descent)
	local origin = cfg.Source.Origin
	local anchor = cfg.Rooms.Descent.Cells[1]
	local srcAnchor = cellCentre(origin, anchor[1], anchor[2], self.cell)
	local function descentPoint(localPos: Vector3): CFrame
		return dcf * CFrame.new(origin + localPos - srcAnchor)
	end
	local A = cfg.Arrival
	for k = 1, Config.MaxPlayers do
		local side = ((k - 1) % 3 - 1) * A.Spread
		local ahead = math.floor((k - 1) / 3) * A.Spread
		local at = descentPoint(A.At + Vector3.new(side, 0, -ahead))
		local look = (dcf - dcf.Position):VectorToWorldSpace(A.Look)
		local pad = Instance.new("Part") -- taste-ok: blender-not-parts invisible arrival pad (PortalService target)
		pad.Name = "Arrival_" .. k
		pad.Size = Vector3.new(2, 0.2, 2)
		pad.CFrame = CFrame.lookAt(at.Position, at.Position + look)
		pad.Anchored, pad.CanCollide, pad.CanQuery, pad.CanTouch = true, false, false, false
		pad.Transparency = 1
		pad:SetAttribute("PortalId", self:padId(k))
		pad.Parent = self.pads
		pad:AddTag(PortalConfig.Tag)
	end
	local C = cfg.ClimbOut
	local out = Instance.new("Part") -- taste-ok: blender-not-parts invisible prompt host on the stair top
	out.Name = "ClimbOut"
	out.Size = C.Size
	out.CFrame = descentPoint(C.At)
	out.Anchored, out.CanCollide, out.CanQuery, out.CanTouch = true, false, false, false
	out.Transparency = 1
	out:SetAttribute("PortalId", "Run" .. self.id .. "_Out")
	out:SetAttribute("Target", Config.ReturnPortal)
	out:SetAttribute("Prompt", C.Prompt)
	out:SetAttribute("Place", C.Object)
	out.Parent = self.pads
	out:AddTag(PortalConfig.Tag)
	self:spawnEnemies()
end

function Run:padId(k: number): string
	return "Run" .. self.id .. "_A" .. k
end

-- Anchor-local offset -> world, for room placement p.
function Run:roomPoint(p, offset: Vector3): Vector3
	return self:roomCF(p) * offset
end

function Run:clearSpot(position: Vector3): boolean
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { self.colliders, self.enemyFolder }
	return #workspace:GetPartBoundsInRadius(position + Vector3.new(0, 3, 0), 2.5, params) == 0
end

-- A placement's box from its cells (world-aligned: the run's grid never turns), floor to RoomHeight up: the room an
-- enemy spawned in is leashed to (EnemyConfig.Leash).
function Run:roomBox(p): { CFrame: CFrame, Size: Vector3 }
	local cell = self.cell
	local lo, hi = Vector3.new(math.huge, 0, math.huge), Vector3.new(-math.huge, 0, -math.huge)
	for _, c in p.cells do
		local centre = cellCentre(self.base, c[1], c[2], cell)
		lo = Vector3.new(math.min(lo.X, centre.X - cell / 2), 0, math.min(lo.Z, centre.Z - cell / 2))
		hi = Vector3.new(math.max(hi.X, centre.X + cell / 2), 0, math.max(hi.Z, centre.Z + cell / 2))
	end
	local height = self.cfg.RoomHeight
	local mid = (lo + hi) / 2
	return { CFrame = CFrame.new(mid.X, self.base.Y + height / 2, mid.Z), Size = Vector3.new(hi.X - lo.X, height, hi.Z - lo.Z) }
end

function Run:spawnAt(typeName: string, position: Vector3, look: Vector3, healthScale: number, room): Model?
	local ok, model = pcall(EnemyService.Spawn, typeName, CFrame.lookAt(position, position + look), self.enemyFolder, room)
	if not ok then
		warn(`[DungeonService] spawn {typeName} failed: {model}`)
		return nil
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.MaxHealth = math.floor(humanoid.MaxHealth * healthScale)
		humanoid.Health = humanoid.MaxHealth
	end
	model:SetAttribute("DungeonRun", self.id)
	return model
end

function Run:spawnEnemies()
	local cfg = self.cfg
	local rng = Random.new(self.seed + 101)
	local extra = math.max(0, self:expected() - 1)
	local healthScale = 1 + extra * cfg.EnemyHealthPerExtraPlayer
	local mainSeen = 0
	for _, p in self.placements do
		local spec = cfg.Spawns[p.room]
		if cfg.Rooms[p.room].Weight then
			mainSeen += 1
			if mainSeen <= cfg.SafeRooms then
				spec = nil -- a quiet first room
			end
		end
		if spec then
			local count = spec.Count + math.floor(extra * spec.PerExtraPlayer)
			-- face the way players come in from
			local look = if p.entry then Vector3.new(STEP[p.entry][1], 0, -STEP[p.entry][2]) else Vector3.new(0, 0, 1)
			for _ = 1, count do
				for _ = 1, 10 do
					local offset = (spec.At or Vector3.zero)
						+ Vector3.new(rng:NextNumber(-1, 1) * spec.Spread, 0, rng:NextNumber(-1, 1) * spec.Spread)
					local at = self:roomPoint(p, offset)
					if self:clearSpot(at) then
						self:spawnAt(spec.Pool[rng:NextInteger(1, #spec.Pool)], at, look, healthScale, self:roomBox(p))
						break
					end
				end
			end
		end
		if p.room == "Sanctum" then
			local B = cfg.Boss
			local at = self:roomPoint(p, B.At)
			local look = Vector3.new(STEP[p.entry][1], 0, -STEP[p.entry][2])
			self.boss = self:spawnAt(B.Type, at, look, 1 + extra * B.HealthPerExtraPlayer, self:roomBox(p))
			self.sanctum = p
		end
	end
end

function Run:expected(): number
	return self.expectedPlayers or 1
end

function Run:join(player: Player)
	if self.members[player] or self.cleared then
		return
	end
	local count = 0
	for _ in self.members do
		count += 1
	end
	if count >= Config.MaxPlayers then
		NotifyService.Send(player, "That run is full.", "Warning")
		return
	end
	local previous = runOf[player]
	if previous and previous ~= self then
		previous:leave(player, "Moved") -- StartRun (admin/tests) can move a player straight from one run to another
	end
	self.members[player] = os.clock()
	runOf[player] = self
	player:SetAttribute("DungeonRun", self.id)
	player:SetAttribute("DungeonKit", self.kitName) -- LightingController grades the dungeon by kit
	local padId = self:padId(count + 1)
	local pad = self.pads:FindFirstChild("Arrival_" .. (count + 1))
	if pad then
		task.spawn(function()
			pcall(player.RequestStreamAroundAsync, player, pad.Position, 3)
		end)
	end
	PortalService.Send(player, padId)
	event:Fire(player, { Kind = "Start", Kit = self.kitName, Name = self.cfg.Name, Lost = self.cfg.Lost,
		Rooms = #self.placements, Players = count + 1, Seed = self.seed })
end

function Run:leave(player: Player, why: string?)
	if not self.members[player] then
		return
	end
	self.members[player] = nil
	if runOf[player] == self then
		runOf[player] = nil
	end
	if player.Parent and runOf[player] == nil then -- not if the player already belongs to another run
		player:SetAttribute("DungeonRun", nil)
		player:SetAttribute("DungeonKit", nil)
		if not self.cleared then
			event:Fire(player, { Kind = "Left", Why = why })
		end
	end
end

function Run:inside(position: Vector3): boolean
	local d = position - self.base
	local b = Config.Area.Bounds
	return math.abs(d.X) <= b and math.abs(d.Z) <= b and d.Y > -60 and d.Y < 120
end

function Run:check()
	local now = os.clock()
	for player, joined in self.members do
		if not player.Parent then
			self:leave(player, "Gone")
		else
			local hrp = living(player)
			local grace = now - joined < PortalConfig.FadeOut + PortalConfig.FadeHold + Config.EmptyGrace
			if not hrp then
				if not grace then
					self:leave(player, "Died")
				end
			elseif self:inside(hrp.Position) then
				self.members[player] = now - (Config.EmptyGrace + 10) -- settled in: no more grace
				if self.sanctum and not self.bossSeen[player] and self.boss and self.boss.Parent then
					local rel = self:roomCF(self.sanctum):PointToObjectSpace(hrp.Position)
					if rel.Z < -8 then -- past the Sanctum's doorway
						self.bossSeen[player] = true
						event:Fire(player, { Kind = "Boss", Name = self.cfg.Boss.Title })
					end
				end
			elseif not grace then
				self:leave(player, "Out")
			end
		end
	end
	if next(self.members) == nil then
		self:destroy()
	end
end

function Run:onKill(model: Model)
	if model:GetAttribute("DungeonRun") ~= self.id then
		return
	end
	self.kills += 1
	if model == self.boss and not self.cleared then
		self:clear()
	end
end

-- A random GearItems id of `tier` that fits the player's class: any armour piece, or their class's weapon.
local function rewardPiece(player: Player, tier: string): string
	local class = if player.Character then CombatService.ClassOf(player.Character) else CombatConfig.DefaultClass
	local bases = {}
	for _, key in GearItems.Bases() do
		local base = GearConfig.Bases[key]
		if base.Class == nil or base.Class == class then
			table.insert(bases, key)
		end
	end
	return GearItems.Id(bases[math.random(1, #bases)], tier)
end

-- Saved clears per kit: data[Progress.Field] = { [kit] = count }.
local function progressOf(player: Player)
	local data = DataService.Get(player)
	if not data then
		return nil
	end
	local field = Config.Progress.Field
	data[field] = data[field] or {}
	return data[field]
end

-- Records a clear; true when it was the player's first clear of this kit.
local function recordClear(player: Player, kitName: string): boolean
	local progress = progressOf(player)
	if not progress then
		return false
	end
	local before = progress[kitName] or 0
	progress[kitName] = before + 1
	DataService.Changed(player)
	return before == 0
end

function Run:clear()
	self.cleared = true
	local cfg = self.cfg
	local seconds = math.floor(os.clock() - self.started)
	local R = cfg.Rewards
	local gold = R.Gold + R.GoldPerRoom * #self.placements
	for player in self.members do
		InventoryService.AddGold(player, gold)
		local items, pending = {}, {}
		for _, item in R.Items do
			local id = item.Id or rewardPiece(player, item.Tier)
			local ok, given = pcall(InventoryService.Give, player, id, item.Qty)
			if ok and given then
				table.insert(items, { Id = id, Qty = item.Qty })
			else
				warn(`[DungeonService] InventoryService.Give {id} failed: {given}`)
				table.insert(pending, id)
			end
		end
		local first = recordClear(player, self.kitName)
		event:Fire(player, { Kind = "Cleared", Title = cfg.ClearedTitle, Gold = gold, Items = items, Pending = pending,
			Kills = self.kills, Seconds = seconds, ReturnIn = Config.ReturnDelay })
		if first and cfg.UnlockToast then
			task.delay(Config.ReturnDelay + 2, function()
				if player.Parent then
					NotifyService.Send(player, cfg.UnlockToast, "Success")
				end
			end)
		end
	end
	-- the rest of the room's enemies go quiet
	for _, model in self.enemyFolder:GetChildren() do
		if model ~= self.boss and model:IsA("Model") then
			EnemyService.Remove(model)
		end
	end
	task.delay(Config.ReturnDelay, function()
		for player in self.members do
			if player.Parent then
				if PortalService.Send(player, Config.ReturnPortal) then
					-- leave the run at the move (screen black), not on the next check() up to CheckEvery after arriving,
					-- so the client's grade swaps back to the village unseen
					task.delay(PortalConfig.FadeOut, function()
						self:leave(player, "Home")
					end)
				end
				if self.kitName == TutorialConfig.Kit then
					TutorialService.Advance(player, "Crypt") -- back in the village: the tutorial's reward lands there
				end
			end
		end
	end)
end

function Run:destroy()
	if self.destroyed then
		return
	end
	self.destroyed = true
	for player in self.members do
		self:leave(player, "Ended")
	end
	runs[self.id] = nil
	for _, model in self.enemyFolder:GetChildren() do
		if model:IsA("Model") then
			EnemyService.Remove(model)
		end
	end
	self.folder:Destroy()
	slotsUsed[self.slot] = nil
end

-- Gathering at the gate -------------------------------------------------------------------------------------

-- One gathering group per (party or public) and kit: [groupKey .. "|" .. kit].
local gathering: { [string]: { players: { Player }, ends: number, kit: string, party: string } } = {}
local gatheringOf: { [Player]: string } = {}

local function groupKey(player: Player): string
	local party = player.PartyId
	return if party and party ~= "" then "party:" .. party else "public"
end

local function startGroup(groupId: string)
	local group = gathering[groupId]
	gathering[groupId] = nil
	if not group then
		return
	end
	local players = {}
	for _, p in group.players do
		gatheringOf[p] = nil
		if p.Parent and living(p) and not runOf[p] then
			table.insert(players, p)
		end
	end
	if #players == 0 then
		return
	end
	local run = DungeonService.StartRun(players, nil, group.kit)
	if run then
		run.party = if string.sub(group.party, 1, 6) == "party:" then group.party else nil
	else
		for _, p in players do
			NotifyService.Send(p, "Sealed. Try again.", "Warning")
		end
	end
end

-- True when `player` has cleared the kit's Unlock kit (or it has none).
function DungeonService.Unlocked(player: Player, kitName: string): boolean
	local need = kitCfg(kitName).Entry.Unlock
	if not need then
		return true
	end
	local progress = progressOf(player)
	return progress ~= nil and (progress[need] or 0) > 0
end

-- A locked kit opens for a party when anyone in it (in the server) has the unlock.
local function partyUnlocked(player: Player, kitName: string): boolean
	if DungeonService.Unlocked(player, kitName) then
		return true
	end
	local party = groupKey(player)
	if party == "public" then
		return false
	end
	for _, other in Players:GetPlayers() do
		if other ~= player and groupKey(other) == party and DungeonService.Unlocked(other, kitName) then
			return true
		end
	end
	return false
end

function DungeonService.Enter(player: Player, kitName: string?)
	local kit = kitName or Config.DefaultKit
	if not kits[kit] or runOf[player] or gatheringOf[player] or not living(player) then
		return
	end
	local cfg = kitCfg(kit)
	if not partyUnlocked(player, kit) then
		NotifyService.Send(player, cfg.Entry.Locked or "Locked", "Warning")
		return
	end
	TutorialService.Advance(player, "Gate")
	local party = groupKey(player)
	-- a party member joins their party's run of this kit while it is still going
	if party ~= "public" then
		for _, run in runs do
			if run.party == party and run.kitName == kit and not run.cleared and not run.destroyed then
				run:join(player)
				return
			end
		end
	end
	local groupId = party .. "|" .. kit
	local group = gathering[groupId]
	if not group then
		group = { players = {}, ends = os.clock() + Config.GatherTime, kit = kit, party = party }
		gathering[groupId] = group
		task.delay(Config.GatherTime, startGroup, groupId)
	end
	table.insert(group.players, player)
	gatheringOf[player] = groupId
	local left = math.max(0, math.ceil(group.ends - os.clock()))
	for _, p in group.players do
		event:Fire(p, { Kind = "Gather", Seconds = left, Count = #group.players })
	end
	if #group.players >= Config.MaxPlayers then
		startGroup(groupId)
	end
end

function DungeonService.StartRun(players: { Player }, seed: number?, kitName: string?)
	local kit = kitName or Config.DefaultKit
	if not kits[kit] then
		return nil
	end
	local ok, run = pcall(Run.new, players, seed, kit)
	if not ok then
		warn(`[DungeonService] {kit} run failed to build: {run}`)
		return nil
	end
	return run
end

function DungeonService.RunOf(player: Player)
	return runOf[player]
end

function DungeonService.Runs()
	local list = {}
	for _, run in runs do
		table.insert(list, run)
	end
	return list
end

-- The prompt pad of a kit whose Entry has a Pad (gate-local), so PortalService gives it a ProximityPrompt.
local function entryPad(cfg)
	local E = cfg.Entry
	local gate = workspace
	for _, name in Config.Gate do
		gate = gate and gate:FindFirstChild(name)
	end
	if not gate or not gate:IsA("PVInstance") then
		warn(`[DungeonService] no gate {table.concat(Config.Gate, ".")}: {cfg.Kit} has no entry`)
		return
	end
	local pad = Instance.new("Part") -- taste-ok: blender-not-parts invisible prompt host on the gate arch
	pad.Name = cfg.Kit .. "Entry"
	pad.Size = E.Pad.Size
	pad.CFrame = (gate :: PVInstance):GetPivot() * CFrame.new(E.Pad.At)
	pad.Anchored, pad.CanCollide, pad.CanQuery, pad.CanTouch = true, false, false, false
	pad.Transparency = 1
	pad:SetAttribute("PortalId", E.Portal)
	pad:SetAttribute("Target", Config.ReturnPortal) -- never used: SetRoute takes the prompt over
	pad:SetAttribute("Prompt", E.Prompt)
	pad:SetAttribute("Place", E.Object)
	pad.Parent = gate
	pad:AddTag(PortalConfig.Tag)
end

function DungeonService.Start()
	event = Net.Get("DungeonEvent")
	root = Instance.new("Folder")
	root.Name = "DungeonRuns"
	root.Parent = workspace
	DataService.OnPrepare(function(_, data)
		data[Config.Progress.Field] = data[Config.Progress.Field] or {}
	end)
	if Config.Enabled then
		for _, kitName in Config.Order do
			local cfg = kitCfg(kitName)
			assert(EnemyConfig.Types[cfg.Boss.Type], `[DungeonService] boss type {cfg.Boss.Type} missing from EnemyConfig`)
			for room, spec in cfg.Spawns do
				for _, typeName in spec.Pool do
					assert(EnemyConfig.Types[typeName], `[DungeonService] {kitName}.{room} spawns unknown {typeName}`)
				end
			end
			if buildKit(cfg) then
				if cfg.Entry.Pad then
					entryPad(cfg)
				end
				PortalService.SetRoute(cfg.Entry.Portal, function(player)
					DungeonService.Enter(player, kitName)
				end)
			end
		end
	end
	EnemyService.Died:Connect(function(model)
		local id = model:GetAttribute("DungeonRun")
		local run = id and runs[id]
		if run then
			run:onKill(model)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		local groupId = gatheringOf[player]
		if groupId and gathering[groupId] then
			local list = gathering[groupId].players
			local i = table.find(list, player)
			if i then
				table.remove(list, i)
			end
		end
		gatheringOf[player] = nil
		local run = runOf[player]
		if run then
			run:leave(player, "Gone")
		end
	end)
	task.spawn(function()
		while true do
			task.wait(Config.CheckEvery)
			for _, run in runs do
				if not run.destroyed then
					run:check()
				end
			end
		end
	end)
end

return DungeonService
