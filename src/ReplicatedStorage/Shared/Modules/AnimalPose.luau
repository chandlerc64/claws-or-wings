--[[
	AnimalPose - code-driven animation for an animal rig (knobs: AnimalMotionConfig). It only writes Motor6D.Transform,
	so it runs anywhere: every client for every player's animal (AnimalMotionController) or a review stage.
	  local motion = AnimalPose.new(model, animalId, kind)   kind = AnimalConfig kind ("Land" / "Flying")
	  motion:Step(state)    state = { Dt, Speed, Run, Grounded, Vy, Turn, Ground, Eat, Hurt }
	      Speed   ground speed, studs/s        Run      0..1, how close to a run (speed over walk speed)
	      Grounded on the floor                 Vy       vertical speed, studs/s
	      Turn    yaw rate, rad/s (banking)     Ground   studs down to the floor (birds, for the landing flare) or nil
	      Eat / Hurt  0..1 through that moment, or nil
	Every wave runs on its own accumulated phase, so a changing speed never makes a joint jump (kit animation.md,
	"never blend the SPEED inside sin"). Joints the rig lacks are skipped.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.AnimalMotionConfig)

local rad, sin, cos, abs, clamp = math.rad, math.sin, math.cos, math.abs, math.clamp
local TAU = 2 * math.pi
local IDENTITY = CFrame.identity

local AnimalPose = {}
AnimalPose.__index = AnimalPose

-- rotation applied as Y, then X, then Z (degrees)
local function yxz(x: number, y: number, z: number): CFrame
	return CFrame.Angles(0, rad(y), 0) * CFrame.Angles(rad(x), 0, 0) * CFrame.Angles(0, 0, rad(z))
end

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

-- a smooth 0..1..0 bump over a moment's progress
local function bump(p: number): number
	return sin(math.pi * clamp(p, 0, 1))
end

function AnimalPose.new(model: Model, id: string, kind: string)
	local self = setmetatable({}, AnimalPose)
	self.Tune = Config.Animals[id] or Config.Animals[Config.Default[kind] or Config.Default.Land]
	self.Joints = {}
	for _, joint in model:GetDescendants() do
		if joint:IsA("Motor6D") then
			self.Joints[joint.Name] = joint
		end
	end
	self.Scale = model:GetScale()
	local seed = Random.new()
	self.Rand = seed
	self.Phase = { Gait = 0, Flap = 0, Idle = seed:NextNumber(0, 100) }
	self.Blend = { Move = 0, Run = 0, Air = 0, Flap = 0, Flare = 0, Fold = 1 }
	self.Look = { Now = 0, To = 0, Next = 0 } -- birds snap their head to a new look; mammals drift
	self.Flick = { At = -1, Next = seed:NextNumber(1, 3) }
	self.Twitch = { At = -1, Next = seed:NextNumber(1, 3), Side = 1 }
	self.AirTime, self.Clock = 0, 0
	self.Pose = {}
	if self.Tune.Crouch then
		self.Frame = AnimalPose.Measure(self.Joints)
	end
	return self
end

-- the rest-pose distances a crouch needs, read off the joints (already scaled with the model):
--   Back  studs from Body1's pivot back to Body2's    Front  studs from Body1's pivot forward to the front legs'
--   Leg   front leg pivot height above the ground (Root sits on the ground)
function AnimalPose.Measure(joints)
	local body = joints.Body1.C1.Position -- Body1's pivot in Body1's own frame
	local leg = joints.LegFL.C0.Position - body
	return {
		Back = (joints.Body2.C0.Position - body).Z,
		Front = -leg.Z,
		Leg = joints.Body1.C0.Position.Y + leg.Y,
	}
end

-- a bite on tall legs: the shoulders sink, Body1 pitches nose-down just enough that Body2's pivot stays put (the
-- rear stays planted after Body2 levels back), and the front legs splay forward so the feet stay on the ground
function AnimalPose:Crouch(e: number)
	local F = self.Frame
	local sink = self.Tune.Crouch.Sink * self.Scale * e
	local pitch = math.asin(clamp(sink / F.Back, 0, 0.7))
	local drop = sink + F.Front * math.sin(pitch)
	local splay = math.acos(clamp(1 - drop / F.Leg, -1, 1))
	self:Set("Body1", CFrame.new(0, -sink, 0) * CFrame.Angles(-pitch, 0, 0))
	self:Set("Body2", CFrame.Angles(pitch, 0, 0))
	self:Set("LegFL", CFrame.Angles(pitch + splay, 0, 0))
	self:Set("LegFR", CFrame.Angles(pitch + splay, 0, 0))
end

function AnimalPose:Set(name: string, cf: CFrame)
	self.Pose[name] = (self.Pose[name] or IDENTITY) * cf
end

-- a left-side wing pose, mirrored onto the right wing
function AnimalPose:Wing(index: number, cf: CFrame)
	local x, y, z = cf:ToEulerAnglesYXZ()
	self:Set("WingL" .. index, cf)
	self:Set("WingR" .. index, CFrame.fromEulerAnglesYXZ(x, -y, -z))
end

function AnimalPose:Chase(key: string, target: number, dt: number)
	local b = self.Blend
	b[key] += (target - b[key]) * (1 - math.exp(-Config.Smooth * dt))
end

function AnimalPose:Step(s)
	local dt = clamp(s.Dt, 0, 0.1)
	self.Clock += dt
	self.AirTime = if s.Grounded then 0 else self.AirTime + dt
	table.clear(self.Pose)
	self:Chase("Move", if s.Grounded and s.Speed > Config.MoveAt then 1 else 0, dt)
	self:Chase("Run", s.Run, dt)
	self:Chase("Air", if s.Grounded then 0 else 1, dt)
	self.Phase.Idle += dt
	if self.Tune.Plan == "Bird" then
		self:Bird(s, dt)
	else
		self:Quad(s, dt)
	end
	for name, joint in self.Joints do
		joint.Transform = self.Pose[name] or IDENTITY
	end
end

-- head and tail life shared by both plans
function AnimalPose:Moments(s, headDip: number, drop: number, chew: number)
	local T = self.Tune
	if s.Eat then
		-- the head reaches down to the ground (drop, studs at scale 1), dips its nose and chews; the shoulders follow
		local e = bump(s.Eat)
		local d = drop * self.Scale * e
		self:Set("Head", CFrame.new(0, -d, -d * 0.4) * yxz(-headDip * e + chew * sin(s.Eat * TAU * 3) * e, 0, 0))
		if not T.Crouch then -- a crouching animal pitches its body in Crouch instead
			self:Set("Body1", yxz(-headDip * 0.18 * e, 0, 0))
		end
	end
	if s.Hurt then
		local h = 1 - s.Hurt
		self:Set("Body1", yxz(-8 * h * h, 0, 12 * sin(s.Hurt * TAU * 1.5) * h))
		self:Set("Head", yxz(18 * h * h, 0, 0))
		if T.Ears then
			self:Set("EarL", yxz(T.Ears.Back * h, 0, 0))
			self:Set("EarR", yxz(T.Ears.Back * h, 0, 0))
		end
	end
end

function AnimalPose:Quad(s, dt: number)
	local T, b, scale = self.Tune, self.Blend, self.Scale
	local move, run, air = b.Move, b.Run, b.Air
	self.Phase.Gait += s.Speed / (T.Stride * scale) * dt * move
	local g = self.Phase.Gait * TAU
	local idle = self.Phase.Idle
	local still = 1 - move

	if T.Gait == "Hop" then
		-- a bound: both back feet push, both front feet reach; the body arcs up between
		local swing = lerp(T.Swing, T.RunSwing, run) * move
		local hop = lerp(T.Hop, T.RunHop, run) * scale * move
		local back, front = sin(g) * swing, sin(g + math.pi * 0.6) * swing
		self:Set("LegBL", yxz(-back, 0, 0))
		self:Set("LegBR", yxz(-back, 0, 0))
		self:Set("LegFL", yxz(front, 0, 0))
		self:Set("LegFR", yxz(front, 0, 0))
		self:Set("Body1", CFrame.new(0, math.max(0, sin(g)) * hop, 0) * yxz(T.HopPitch * sin(g) * move, 0, 0))
		self:Set("Body2", yxz(-T.Spine * sin(g + 0.8) * move, 0, 0))
		self:Set("Head", yxz(-T.HopPitch * 0.7 * sin(g) * move, 0, 0))
	else
		-- a trot (diagonal pairs) that becomes a gallop (front pair, then back pair) as it speeds up
		local swing = lerp(T.Swing, T.RunSwing, run) * move
		local offsets = { -- cycles: trot -> gallop
			LegFL = lerp(0, 0, run), LegFR = lerp(0.5, 0.1, run),
			LegBL = lerp(0.5, 0.5, run), LegBR = lerp(0, 0.62, run),
		}
		for leg, off in offsets do
			self:Set(leg, yxz(swing * sin(g + off * TAU), 0, 0))
		end
		local bob = T.Bob * scale * move * (1 - cos(2 * g)) / 2
		local pitch = T.RunPitch * run * move * sin(g)
		self:Set("Body1", CFrame.new(0, bob, 0) * yxz(pitch, 0, 0))
		self:Set("Body2", yxz(-T.Spine * run * move * sin(g + 1.2), 0, 0))
		self:Set("Head", yxz(-pitch * 0.8 + T.Head.Nod * move * sin(2 * g), 0, 0))
	end

	-- standing: breathing, a slow look around
	local H = T.Head
	self:Set("Body1", CFrame.new(0, T.Breath * scale * sin(idle * TAU * 0.3) * still, 0))
	local look = sin(idle * TAU * H.LookHz) * 0.7 + sin(idle * TAU * H.LookHz * 2.3 + 1) * 0.3
	self:Set("Head", yxz(3 * sin(idle * TAU * H.LookHz * 0.7) * still, H.Look * look * still, 0))

	-- tail: a wave down the chain, lifted at a run
	local tail = T.Tail
	for i = 1, 4 do
		local wave = tail.Sway * sin(idle * TAU * tail.Hz * (1 + move) - i * tail.Lag)
		self:Set("Tail" .. i, yxz(if i == 1 then -tail.Lift * run * move else 0, wave * (if i == 1 then 1 else 0.7), 0))
	end

	-- ears: a twitch now and then, laid back at a run
	if T.Ears then
		local E, tw = T.Ears, self.Twitch
		if self.Clock >= tw.Next then
			tw.At, tw.Next, tw.Side = self.Clock, self.Clock + self.Rand:NextNumber(E.Every[1], E.Every[2]), if self.Rand:NextNumber() < 0.5 then 1 else -1
		end
		local twitch = E.Twitch * bump((self.Clock - tw.At) / 0.25)
		self:Set("EarL", yxz(E.Back * run * move + (if tw.Side < 0 then twitch else 0), 0, 0))
		self:Set("EarR", yxz(E.Back * run * move + (if tw.Side > 0 then twitch else 0), 0, 0))
	end

	-- in the air (a jump or a fall): legs reach out front and back, nose follows the climb
	if air > 0.01 then
		local A = T.Air
		self:Set("LegFL", yxz(A.Reach * air, 0, 0))
		self:Set("LegFR", yxz(A.Reach * air, 0, 0))
		self:Set("LegBL", yxz(-A.Reach * air, 0, 0))
		self:Set("LegBR", yxz(-A.Reach * air, 0, 0))
		self:Set("Body1", yxz(clamp(s.Vy / 20, -1, 1) * A.Pitch * air, 0, 0))
	end

	self:Moments(s, H.EatDip, H.Drop, H.Chew)
	if s.Eat and T.Crouch then
		self:Crouch(bump(s.Eat))
	end
end

function AnimalPose:Bird(s, dt: number)
	local T, b, scale = self.Tune, self.Blend, self.Scale
	local F, G, A, L = T.Flap, T.Glide, T.Air, T.Flare
	local move, air = b.Move, b.Air

	-- what the wings want: flap to take off and to climb or speed along, glide when sinking, flare to land
	local takeoff = not s.Grounded and self.AirTime < 0.45
	local flap = if s.Grounded then 0 elseif takeoff or s.Vy > 1 then 1 elseif s.Vy < -2 then 0 else 0.55
	local flare = if not s.Grounded and s.Vy < -0.5 and s.Ground and s.Ground < L.Dist * scale then 1 else 0
	self:Chase("Flap", flap, dt)
	self:Chase("Flare", flare, dt)
	self:Chase("Fold", if s.Grounded then 1 else 0, dt * 0.8)
	self.Phase.Flap += F.Hz * (if takeoff then F.Takeoff else 1) * dt * math.max(b.Flap, 0.15)

	-- wings: flight pose (flap wave over glide), the landing flare on top, folded on the ground
	local fp = self.Phase.Flap * TAU
	local mid = (F.Up - F.Down) / 2
	local amp = (F.Up + F.Down) / 2 * b.Flap
	local glideSway = G.Sway * sin(self.Phase.Idle * TAU * G.Hz) * (1 - b.Flap)
	local spread = {}
	for i = 1, 3 do
		local lift = (mid * b.Flap + G.Dihedral * (1 - b.Flap)) / i + amp * sin(fp - (i - 1) * F.Lag) / (if i == 1 then 1 else 1.6)
		lift += glideSway / i + L.Wing * b.Flare / i
		local sweep = if i == 1 then -6 * b.Flap * cos(fp) - L.Sweep * b.Flare else 0
		spread[i] = yxz(0, sweep, -lift) -- left wing up = -Z
	end
	local fold = T.Fold
	for i = 1, 3 do
		local f = fold["Wing" .. i]
		self:Wing(i, spread[i]:Lerp(yxz(f[1], f[2], f[3]), b.Fold))
	end

	-- body: climb pitch and bank in the air, the flare's nose-up, a hop or strut on the ground
	local bank = clamp(-s.Turn / 3, -1, 1) * A.Bank * air
	self:Set("Body1", yxz(clamp(s.Vy / 12, -1, 1) * A.Pitch * air * (1 - b.Flare) + L.Pitch * b.Flare, 0, bank))
	local tuck = A.Tuck * air * (1 - b.Flare)
	self:Set("LegL", yxz(-tuck + L.Legs * b.Flare, 0, 0))
	self:Set("LegR", yxz(-tuck + L.Legs * b.Flare, 0, 0))

	self.Phase.Gait += s.Speed / (T.Stride * scale) * dt * move
	local g = self.Phase.Gait * TAU
	if T.Gait == "Hop" then
		local hop = T.Hop * scale * move * math.max(0, sin(g))
		self:Set("Body1", CFrame.new(0, hop, 0))
		self:Set("LegL", yxz(T.Swing * move * sin(g), 0, 0))
		self:Set("LegR", yxz(T.Swing * move * sin(g), 0, 0))
	else
		self:Set("LegL", yxz(T.Swing * move * sin(g), 0, 0))
		self:Set("LegR", yxz(T.Swing * move * sin(g + math.pi), 0, 0))
		self:Set("Body1", CFrame.new(0, 0.04 * scale * move * (1 - cos(2 * g)) / 2, 0))
		self:Set("Head", CFrame.new(0, 0, -T.Thrust * scale * move * (0.5 + 0.5 * sin(2 * g))))
	end

	-- head: birds snap to a new look and hold it; tail flicks now and then
	local H, look = T.Head, self.Look
	if self.Clock >= look.Next then
		look.To = self.Rand:NextNumber(-H.Look, H.Look) * (1 - air)
		look.Next = self.Clock + self.Rand:NextNumber(H.Snap[1], H.Snap[2])
	end
	look.Now += (look.To - look.Now) * (1 - math.exp(-25 * dt))
	self:Set("Head", yxz(-clamp(s.Vy / 12, -1, 1) * A.Pitch * 0.6 * air, look.Now, 0))
	local fl = self.Flick
	if self.Clock >= fl.Next then
		fl.At, fl.Next = self.Clock, self.Clock + self.Rand:NextNumber(T.Tail.Every[1], T.Tail.Every[2])
	end
	self:Set("Tail1", yxz(-T.Tail.Flick * bump((self.Clock - fl.At) / 0.18) - 8 * b.Flare, 0, 0))

	-- a bite is two quick pecks
	if s.Eat then
		local e = abs(sin(s.Eat * TAU))
		self:Set("Head", yxz(-H.Peck * e, 0, 0))
		self:Set("Body1", yxz(-H.Peck * 0.35 * e, 0, 0))
	end
	self:Moments({ Hurt = s.Hurt }, 0, 0, 0)
end

return AnimalPose
