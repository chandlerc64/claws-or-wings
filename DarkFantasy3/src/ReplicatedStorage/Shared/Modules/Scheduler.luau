--[[
	Scheduler — the client's ONE RenderStepped + ONE Heartbeat connection (SchedulerConfig). Every per-frame client job binds
	here instead of connecting its own signal, and runs inside debug.profilebegin(<Name>) so the MicroProfiler shows one
	labelled block per system under "Scheduler.Render" / "Scheduler.Heartbeat".
	  local job = Scheduler.Bind(name, tier, fn)   fn(dt) every frame of that tier (dt = real seconds since its last run)
	  local job = Scheduler.Every(name, seconds, fn)   fn(dt) every `seconds` on Heartbeat (the old `while true do ...
	                                               task.wait(seconds) end` polls: refreshes, checks, clocks)
	  job:Stop()                                   unbinds (transient jobs: fly-ins, fades)
	  Scheduler.Due(item, dt, position, radius)    per-item LOD (Config.Lod / a lod table as 5th arg): nil = skip, else owed dt
	  Scheduler.OnScreen(position, radius)         the camera frustum test Due uses (this frame's camera)
	  Scheduler.Eye()                              this frame's camera position
	A job that errors is reported once and keeps its slot (like a plain connection would keep firing).
	Measuring (Studio / MCP): set the LocalPlayer attribute PerfStats = true and every Config.Stats.Every seconds each job's Lua
	time (ms per second) lands as an attribute on LocalPlayer.SchedulerStats; PerfStats = "Drive" also runs the Render jobs from
	Heartbeat (a hidden Studio window renders no frames, so RenderStepped never fires there).
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.SchedulerConfig)

local Scheduler = {}

local Job = {}
Job.__index = Job

function Job:Stop()
	self.On = false
end

local lists = { Render = {}, Heartbeat = {} }
local camera = { CFrame = CFrame.identity, Eye = Vector3.zero, TanX = 1, TanY = 1, SecX = 1.5, SecY = 1.5 }
local stagger = 0

local function readCamera()
	local cam = workspace.CurrentCamera
	local cf = cam.CFrame
	local size = cam.ViewportSize
	local tanY = math.tan(math.rad(cam.FieldOfView) / 2)
	local tanX = tanY * size.X / math.max(size.Y, 1)
	camera.CFrame, camera.Eye, camera.TanX, camera.TanY = cf, cf.Position, tanX, tanY
	camera.SecX, camera.SecY = math.sqrt(1 + tanX * tanX), math.sqrt(1 + tanY * tanY)
end

local function add(phase: string, name: string, every: number, owed: number, fn: (number) -> ())
	local job = setmetatable({ Name = name, Fn = fn, Every = every, Owed = owed, On = true, Time = 0 }, Job)
	table.insert(lists[phase], job)
	return job
end

function Scheduler.Bind(name: string, tier: string, fn: (number) -> ())
	local T = assert(Config.Tiers[tier], tier)
	local every = if T.Hz then 1 / T.Hz else 0
	stagger = (stagger + 0.618) % 1 -- golden-ratio phases: reduced-rate jobs spread over different frames
	return add(T.Phase, name, every, every * stagger, fn)
end

-- First run `seconds` after binding, like the task.wait(seconds) it replaces (run fn once yourself for a poll-first loop).
function Scheduler.Every(name: string, seconds: number, fn: (number) -> ())
	return add("Heartbeat", name, seconds, 0, fn)
end

function Scheduler.Eye(): Vector3
	return camera.Eye
end

function Scheduler.OnScreen(position: Vector3, radius: number): boolean
	local rel = camera.CFrame:PointToObjectSpace(position)
	local depth = -rel.Z
	if depth < -radius then
		return false
	end
	return math.abs(rel.X) <= depth * camera.TanX + radius * camera.SecX and math.abs(rel.Y) <= depth * camera.TanY + radius * camera.SecY
end

function Scheduler.Due(item, dt: number, position: Vector3, radius: number, lod): number?
	local L = lod or Config.Lod
	if not item.Owed then
		stagger = (stagger + 0.618) % 1
		item.Owed = stagger / L.FarHz -- far items start on different frames
	end
	item.Owed += dt
	if not Scheduler.OnScreen(position, radius * L.Margin) then
		return nil
	end
	if (position - camera.Eye).Magnitude > L.Near + radius and item.Owed < 1 / L.FarHz then
		return nil
	end
	local owed = item.Owed
	item.Owed = 0
	return owed
end

local function run(list, dt: number)
	local dead = false
	for _, job in list do
		if not job.On then
			dead = true
			continue
		end
		job.Owed += dt
		if job.Owed + dt * 0.5 >= job.Every then -- (half a frame of slack: 60 fps hits a 30 Hz tier every 2nd frame exactly)
			local owed = job.Owed
			job.Owed = 0
			debug.profilebegin(job.Name)
			local began = os.clock()
			local ok, err = pcall(job.Fn, owed)
			job.Time += os.clock() - began
			debug.profileend()
			if not ok and not job.Failed then
				job.Failed = true
				task.spawn(error, `[Scheduler] {job.Name}: {err}`)
			end
		end
	end
	if dead then
		for i = #list, 1, -1 do
			if not list[i].On then
				table.remove(list, i)
			end
		end
	end
end

-- PerfStats: every job's ms per second since the last report, as attributes (see the header).
local reported, flag = os.clock(), nil
local function report()
	local now = os.clock()
	if now - reported < Config.Stats.Every then
		return
	end
	local span = now - reported
	reported = now
	local player = Players.LocalPlayer
	flag = player and player:GetAttribute("PerfStats")
	local folder = player and player:FindFirstChild("SchedulerStats")
	if flag and not folder then
		folder = Instance.new("Configuration")
		folder.Name, folder.Parent = "SchedulerStats", player
	end
	for phase, list in lists do
		for _, job in list do
			if folder and flag then
				folder:SetAttribute(phase .. "_" .. job.Name:gsub("%W", "_"), math.round(job.Time / span * 1e5) / 100)
			end
			job.Time = 0
		end
	end
end

RunService.RenderStepped:Connect(function(dt)
	debug.profilebegin("Scheduler.Render")
	readCamera()
	run(lists.Render, dt)
	debug.profileend()
end)

RunService.Heartbeat:Connect(function(dt)
	debug.profilebegin("Scheduler.Heartbeat")
	readCamera()
	if flag == "Drive" then
		run(lists.Render, dt)
	end
	run(lists.Heartbeat, dt)
	report()
	debug.profileend()
end)

return Scheduler
