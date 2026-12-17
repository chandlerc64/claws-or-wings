--[[
	CombatController - the client half of the combat core (CombatConfig; CombatService decides every hit).

	Input: an Input Action System context (CombatContext) with two actions, Attack and Ability, each bound for
	keyboard/mouse, gamepad and touch (two on-screen UiPack buttons shown only when the preferred input is touch).
	The press is predicted locally (slash / dash / sound right away when the local cooldown and the replicated
	stamina / mana allow it) and sent to the server as CombatAction { Action, Aim }.

	Feedback from CombatEvent: slashes for other players' swings, wizard bolts and their bursts, the nova ring,
	damage numbers, a white hit flash on what was hit, a crimson telegraph on enemies winding up, camera shake,
	a red screen edge when you are hurt (steel blue when the block took it).
	The stamina / mana bars (UiPack.Bar) sit bottom centre; the HUD pass (plan item 7) restyles them.
]]
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local SoundController = require(script.Parent.SoundController)
local ClientState = require(script.Parent.Parent.State.ClientState)

local CombatController = {}

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local action -- CombatAction bridge
local effects = Instance.new("Folder")
effects.Name = "CombatEffects"

local FONT = Font.fromEnum(Enum.Font.Fondamento)
local attackReady, abilityReady = 0, 0
local localCombo, lastSwing = 0, 0
local bolts: { [number]: { part: BasePart, alive: boolean } } = {}

-- Helpers ----------------------------------------------------------------------------------------------------

local function myCharacter(): Model?
	local c = player.Character
	local h = c and c:FindFirstChildOfClass("Humanoid")
	return if h and h.Health > 0 then c else nil
end

local function classOf(character: Model): string
	local class = character:GetAttribute("Class") or character:GetAttribute(Config.ClassAttribute)
	return if type(class) == "string" and Config.Classes[class] then class else Config.DefaultClass
end

local function sound(name: string, at: Instance?, pitch: number?)
	SoundController.Play(Config.Feel.Sounds[name] or name, at, pitch)
end

-- Camera shake: decaying random tilt applied after the camera scripts each frame.
local shake = 0
local function addShake(amount: number)
	shake = math.max(shake, amount)
end

-- One-off effect part: anchored, no collision, cleaned up by Debris.
local function effectPart(props, life: number): Part
	local part = Instance.new("Part") -- taste-ok: blender-not-parts transient VFX holder (trail / light / particles), invisible or a short-lived glow
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = true, false, false, false, false
	part.Material = Enum.Material.Neon
	for key, value in props do
		(part :: any)[key] = value
	end
	part.Parent = effects
	Debris:AddItem(part, life)
	return part
end

local function burst(position: Vector3, color: Color3, count: number, speed: number)
	local part = effectPart({ Size = Vector3.one * 0.2, Transparency = 1, Position = position }, 1.5)
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = color, 12, 4
	light.Parent = part
	TweenService:Create(light, TweenInfo.new(0.35), { Brightness = 0 }):Play()
	local emitter = Instance.new("ParticleEmitter")
	emitter.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
	emitter.LightEmission = 1
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
	emitter.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(1, 1) })
	emitter.Lifetime = NumberRange.new(0.2, 0.45)
	emitter.Speed = NumberRange.new(speed * 0.5, speed)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Drag = 6
	emitter.Rate = 0
	emitter.Parent = part
	emitter:Emit(count)
end

-- A damage number that pops, floats up and fades.
local function number(position: Vector3, text: string, color: Color3, big: boolean)
	local anchor = effectPart({ Size = Vector3.one * 0.1, Transparency = 1, Position = position + Vector3.new(math.random(-8, 8) / 10, 1.5, math.random(-8, 8) / 10) }, Config.Feel.NumberTime + 0.2)
	local gui = Instance.new("BillboardGui")
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Size = UDim2.fromScale(if big then 5 else 3.6, if big then 2.4 else 1.8)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 120
	gui.Parent = anchor
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = FONT
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = color
	label.TextStrokeTransparency = 0.2
	label.TextStrokeColor3 = Color3.fromRGB(12, 4, 18)
	label.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Scale = 0.4
	scale.Parent = label
	TweenService:Create(scale, TweenInfo.new(0.12, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	TweenService:Create(gui, TweenInfo.new(Config.Feel.NumberTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { StudsOffset = Vector3.new(0, Config.Feel.NumberRise, 0) }):Play()
	TweenService:Create(label, TweenInfo.new(Config.Feel.NumberTime * 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, Config.Feel.NumberTime * 0.5), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
end

-- A Highlight that flashes on a model and fades.
local function flash(model: Instance, color: Color3, time: number, startFill: number)
	local highlight = Instance.new("Highlight")
	highlight.Adornee = model
	highlight.DepthMode = Enum.HighlightDepthMode.Occluded
	highlight.FillColor, highlight.OutlineColor = color, color
	highlight.FillTransparency, highlight.OutlineTransparency = startFill, 0.2
	highlight.Parent = effects
	TweenService:Create(highlight, TweenInfo.new(time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { FillTransparency = 1, OutlineTransparency = 1 }):Play()
	Debris:AddItem(highlight, time + 0.05)
end

-- Slash: a blade-shaped trail swept in an arc in front of the swinger's head. Alternating sides per combo step.
local function slash(character: Model, aim: Vector3, combo: number, color: Color3, reach: number)
	local head = character:FindFirstChild("Head") :: BasePart?
	if not head then
		return
	end
	local flat = Vector3.new(aim.X, 0, aim.Z)
	local look = if flat.Magnitude > 0.1 then flat.Unit else head.CFrame.LookVector
	local pivotAt = head.Position + Vector3.new(0, -0.6, 0)
	if character == player.Character and (camera.CFrame.Position - head.Position).Magnitude < 1.5 then
		pivotAt = camera.CFrame.Position + Vector3.new(0, -0.7, 0) -- first person: sweep in front of the eyes
	end
	local base = CFrame.lookAt(pivotAt, pivotAt + look)
	local side = if combo % 2 == 1 then 1 else -1
	local tilt = math.rad(if combo % 2 == 1 then -18 else 22)
	local blade = effectPart({ Size = Vector3.one * 0.1, Transparency = 1, CFrame = base }, 0.6)
	local inner, outer = Instance.new("Attachment"), Instance.new("Attachment")
	inner.Position, outer.Position = Vector3.new(0, 0, -reach * 0.35), Vector3.new(0, 0, -reach * 0.8)
	inner.Parent, outer.Parent = blade, blade
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = inner, outer
	trail.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
	trail.LightEmission = 0.9
	trail.Lifetime = 0.13
	trail.MinLength = 0
	trail.FaceCamera = false
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.05), NumberSequenceKeypoint.new(1, 1) })
	trail.WidthScale = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 0.2) })
	trail.Parent = blade
	local start, sweep, duration = math.rad(-70) * side, math.rad(140) * side, 0.13
	local t0 = os.clock()
	local job
	job = Scheduler.Bind("CombatSlash", "Frame", function()
		local a = math.min((os.clock() - t0) / duration, 1)
		local eased = 1 - (1 - a) ^ 3
		blade.CFrame = base * CFrame.Angles(0, 0, tilt) * CFrame.Angles(0, start - sweep * eased, 0)
		if a >= 1 then
			job:Stop()
			trail.Enabled = false
		end
	end)
end

local function boltVisual(id: number, origin: Vector3, dir: Vector3, speed: number, range: number, color: Color3)
	local core = effectPart({ Shape = Enum.PartType.Ball, Size = Vector3.one * 0.9, Color = color, CFrame = CFrame.new(origin) }, range / speed + 1)
	local glow = Instance.new("PointLight")
	glow.Color, glow.Range, glow.Brightness = color, 10, 3
	glow.Parent = core
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Position, a1.Position = Vector3.new(0, 0.35, 0), Vector3.new(0, -0.35, 0)
	a0.Parent, a1.Parent = core, core
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Color = ColorSequence.new(color, Color3.fromRGB(40, 0, 60))
	trail.LightEmission = 1
	trail.Lifetime = 0.25
	trail.FaceCamera = true
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(1, 1) })
	trail.Parent = core
	local entry = { part = core, alive = true }
	bolts[id] = entry
	local travelled = 0
	local job
	job = Scheduler.Bind("CombatBolt", "Frame", function(dt)
		if not entry.alive or travelled >= range then
			job:Stop()
			core.Transparency = 1
			glow.Enabled = false
			return
		end
		travelled = math.min(travelled + speed * dt, range)
		core.CFrame = CFrame.new(origin + dir * travelled)
	end)
end

-- Screen edges (red when hurt, steel blue when the block took the hit).
local edges: { Frame } = {}
local function buildEdges(screen: ScreenGui)
	local specs = {
		{ UDim2.new(1, 0, 0.22, 0), UDim2.new(0, 0, 0, 0), 90 },
		{ UDim2.new(1, 0, 0.22, 0), UDim2.new(0, 0, 0.78, 0), -90 },
		{ UDim2.new(0.16, 0, 1, 0), UDim2.new(0, 0, 0, 0), 0 },
		{ UDim2.new(0.16, 0, 1, 0), UDim2.new(0.84, 0, 0, 0), 180 },
	}
	for _, spec in specs do
		local frame = Instance.new("Frame")
		frame.BorderSizePixel = 0
		frame.Size, frame.Position = spec[1], spec[2]
		frame.BackgroundTransparency = 1
		frame.ZIndex = 0
		local gradient = Instance.new("UIGradient")
		gradient.Rotation = spec[3]
		gradient.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 1) })
		gradient.Parent = frame
		frame.Parent = screen
		table.insert(edges, frame)
	end
end

local function edgeFlash(color: Color3, strength: number)
	for _, frame in edges do
		frame.BackgroundColor3 = color
		frame.BackgroundTransparency = 1 - strength
		TweenService:Create(frame, TweenInfo.new(Config.HurtFlash, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 }):Play()
	end
end

-- Bars --------------------------------------------------------------------------------------------------------

local bars = {}
local function buildBars(screen: ScreenGui)
	local holder = Instance.new("Frame")
	holder.Name = "CombatBars"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 1)
	holder.Position = UDim2.new(0.5, 0, 1, -18)
	holder.Size = UDim2.fromOffset(300, 34)
	holder.Parent = screen
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, 6)
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = Enum.VerticalAlignment.Bottom
	list.Parent = holder
	for i, spec in { { "Stamina", Color3.fromRGB(196, 170, 112) }, { "Mana", Color3.fromRGB(150, 70, 255) } } do
		local bar = UiPack.Bar({ Name = spec[1], Size = UDim2.fromOffset(300, 14), LayoutOrder = i, Parent = holder })
		local progress = bar:FindFirstChild("Progress")
		if progress and progress:IsA("GuiObject") then
			for _, child in progress:GetChildren() do
				if child:IsA("UIGradient") then
					child:Destroy()
				end
			end
			if progress:IsA("ImageLabel") then
				progress.ImageColor3 = spec[2]
			end
			progress.BackgroundColor3 = spec[2]
		end
		bars[spec[1]] = bar
	end
end

local function updateBars()
	local character = myCharacter()
	for name, bar in bars do
		local max = character and character:GetAttribute("Max" .. name) or 0
		bar.Visible = max > 0
		if max > 0 then
			UiPack.SetBar(bar, (character:GetAttribute(name) or 0) / max)
		end
	end
end

-- Local actions -----------------------------------------------------------------------------------------------

local function aim(): Vector3
	return camera.CFrame.LookVector
end

local function dash(character: Model, ability)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid then
		return
	end
	local dir = humanoid.MoveDirection
	if dir.Magnitude < 0.1 then
		local look = camera.CFrame.LookVector
		dir = -Vector3.new(look.X, 0, look.Z) -- standing still: hop back
	end
	dir = Vector3.new(dir.X, 0, dir.Z).Unit
	local attachment = Instance.new("Attachment")
	attachment.Parent = root
	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = attachment
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis, velocity.SecondaryTangentAxis = Vector3.xAxis, Vector3.zAxis
	velocity.PlaneVelocity = Vector2.new(dir.X, dir.Z) * (ability.Distance / ability.Duration)
	velocity.MaxForce = 1e6
	velocity.Parent = root
	Debris:AddItem(attachment, ability.Duration)
	Debris:AddItem(velocity, ability.Duration)
	local fov = camera.FieldOfView
	camera.FieldOfView = fov + 8
	TweenService:Create(camera, TweenInfo.new(ability.Duration * 1.6, Enum.EasingStyle.Quad), { FieldOfView = fov }):Play()
end

local function onAttack()
	local character = myCharacter()
	if not character or character:GetAttribute("Blocking") or ClientState.MenuOpen() then -- a click in an open window (Gear, Settings...) is not a swing
		return
	end
	local stats = Config.Classes[classOf(character)]
	local attack = stats.Attack
	local now = os.clock()
	if now < attackReady then
		return
	end
	if (character:GetAttribute("Stamina") or 0) < (attack.Stamina or 0) or (character:GetAttribute("Mana") or 0) < (attack.Mana or 0) then
		edgeFlash(Color3.fromRGB(90, 90, 110), 0.25) -- too tired
		return
	end
	attackReady = now + attack.Cooldown
	local look = aim()
	if attack.Kind == "Melee" then
		localCombo = if now - lastSwing > Config.ComboReset then 1 else localCombo % #attack.Chain + 1
		lastSwing = now
		local combo = localCombo
		task.delay(math.max(attack.Windup - 0.06, 0), function()
			if myCharacter() then
				slash(character, look, combo, stats.Color, attack.Range)
			end
		end)
		sound("Swing", nil, if combo == #attack.Chain then 0.85 else 0.95 + math.random() * 0.15)
	else
		sound("Swing", nil, 1.5)
	end
	action:Fire({ Action = "Attack", Aim = look })
end

local function onAbility(pressed: boolean)
	local character = myCharacter()
	if not character then
		return
	end
	local ability = Config.Classes[classOf(character)].Ability
	if ability.Kind == "Block" then
		action:Fire({ Action = if pressed then "Ability" else "AbilityEnd" })
		return
	end
	if not pressed then
		return
	end
	local now = os.clock()
	if now < abilityReady then
		return
	end
	if (character:GetAttribute("Stamina") or 0) < (ability.Stamina or 0) or (character:GetAttribute("Mana") or 0) < (ability.Mana or 0) then
		edgeFlash(Color3.fromRGB(90, 90, 110), 0.25)
		return
	end
	abilityReady = now + ability.Cooldown
	if ability.Kind == "Dodge" then
		dash(character, ability)
	end
	action:Fire({ Action = "Ability", Aim = aim() })
end

-- Input Action System context. Touch gets two UiPack buttons (bound as UIButton) when touch is the preferred input.
local function buildInput(screen: ScreenGui)
	local folder = Instance.new("Folder")
	folder.Name = "CombatInputs"
	local context = Instance.new("InputContext")
	context.Name = "CombatContext"
	context.Priority = 1000
	context.Parent = folder

	local touch = Instance.new("Frame")
	touch.Name = "CombatTouch"
	touch.BackgroundTransparency = 1
	touch.AnchorPoint = Vector2.new(1, 1)
	touch.Position = UDim2.new(1, -24, 1, -150)
	touch.Size = UDim2.fromOffset(150, 132)
	touch.Parent = screen
	local attackButton = UiPack.Button("Red", "STRIKE", nil, { Name = "Attack", Size = UDim2.fromOffset(150, 60), Position = UDim2.fromOffset(0, 0), Parent = touch })
	local abilityButton = UiPack.Button("Dark", "SKILL", nil, { Name = "Ability", Size = UDim2.fromOffset(150, 60), Position = UDim2.fromOffset(0, 70), Parent = touch })

	local function makeAction(name: string, keys: { KeyCode }, gamepad: Enum.KeyCode, button: GuiButton): InputAction
		local inputAction = Instance.new("InputAction")
		inputAction.Name = name
		inputAction.Type = Enum.InputActionType.Bool
		for i, key in keys do
			local binding = Instance.new("InputBinding")
			binding.Name = "Keyboard" .. i
			binding.KeyCode = key
			binding.Parent = inputAction
		end
		local pad = Instance.new("InputBinding")
		pad.Name = "Gamepad"
		pad.KeyCode = gamepad
		pad.Parent = inputAction
		local tap = Instance.new("InputBinding")
		tap.Name = "Touch"
		tap.UIButton = button
		tap.Parent = inputAction
		inputAction.Parent = context
		return inputAction
	end
	local attackAction = makeAction("Attack", { Config.Input.Attack.Keyboard }, Config.Input.Attack.Gamepad, attackButton)
	local abilityAction = makeAction("Ability", { Config.Input.Ability.Keyboard, Config.Input.AbilityKey }, Config.Input.Ability.Gamepad, abilityButton)
	folder.Parent = player:WaitForChild("PlayerScripts")

	attackAction.Pressed:Connect(onAttack)
	abilityAction.Pressed:Connect(function()
		onAbility(true)
	end)
	abilityAction.Released:Connect(function()
		onAbility(false)
	end)

	local function updateTouch()
		touch.Visible = UserInputService.PreferredInput == Enum.PreferredInput.Touch
	end
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(updateTouch)
	updateTouch()
end

-- Events from the server -------------------------------------------------------------------------------------

local function onEvent(payload)
	if type(payload) ~= "table" then
		return
	end
	local kind = payload.Kind
	local mine = player.Character
	if kind == "Swing" then
		if payload.Character ~= mine and payload.Character then
			local stats = Config.Classes[payload.Class] or Config.Classes[Config.DefaultClass]
			slash(payload.Character, payload.Aim, payload.Combo, stats.Color, stats.Attack.Range or 6)
			sound("Swing", payload.Character:FindFirstChild("Head"))
		end
	elseif kind == "Bolt" then
		local color = Config.Classes.Wizard.Color
		boltVisual(payload.Id, payload.Origin, payload.Dir, payload.Speed, payload.Range, color)
	elseif kind == "BoltEnd" then
		local entry = bolts[payload.Id]
		if entry then
			entry.alive = false
			bolts[payload.Id] = nil
		end
		burst(payload.Position, Config.Classes.Wizard.Color, 18, 14)
	elseif kind == "Nova" then
		local color = Config.Classes.Wizard.Color
		local ring = effectPart({ Shape = Enum.PartType.Cylinder, Color = color, Transparency = 0.2, Size = Vector3.new(0.3, 2, 2), CFrame = CFrame.new(payload.Position - Vector3.new(0, 2.4, 0)) * CFrame.Angles(0, 0, math.rad(90)) }, 0.8)
		TweenService:Create(ring, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(0.3, payload.Radius * 2, payload.Radius * 2), Transparency = 1 }):Play()
		burst(payload.Position, color, 30, 20)
		if payload.Character == mine then
			addShake(Config.Feel.Shake * 2)
		end
	elseif kind == "Hit" then
		local target = payload.Target
		if target then
			flash(target, Color3.new(1, 1, 1), Config.Feel.FlashTime, 0.25)
			sound("Hit", target.PrimaryPart or target:FindFirstChildWhichIsA("BasePart"), 0.9 + math.random() * 0.2)
		end
		local color = if payload.Crit then Color3.fromRGB(255, 70, 90) else Color3.fromRGB(240, 232, 220)
		number(payload.Position, tostring(payload.Amount), color, payload.Crit)
		burst(payload.Position, if payload.Crit then Color3.fromRGB(200, 20, 40) else Color3.fromRGB(230, 220, 200), 10, 12)
		if payload.Attacker == player then
			addShake(Config.Feel.Shake * (if payload.Crit then 1.8 else 1))
		end
	elseif kind == "Hurt" then
		local target = payload.Target
		if target == mine then
			if payload.Blocked then
				edgeFlash(Color3.fromRGB(150, 180, 220), 0.45)
				addShake(Config.Feel.HurtShake * 0.4)
			else
				edgeFlash(Color3.fromRGB(170, 0, 20), 0.75)
				addShake(Config.Feel.HurtShake)
			end
		elseif target then
			flash(target, Color3.fromRGB(200, 20, 40), Config.Feel.FlashTime, 0.4)
		end
		if payload.Amount > 0 and target ~= mine then
			number(payload.Position, tostring(payload.Amount), Color3.fromRGB(255, 60, 60), false)
		end
		if payload.Blocked then
			burst(payload.Position + Vector3.new(0, 0.5, 0), Color3.fromRGB(190, 210, 255), 14, 16)
		end
	elseif kind == "Dodged" then
		number(payload.Position, "dodged", Color3.fromRGB(200, 190, 255), false)
	elseif kind == "GuardBreak" then
		number(payload.Target:GetPivot().Position, "guard broken", Color3.fromRGB(255, 150, 90), true)
		if payload.Target == mine then
			addShake(Config.Feel.HurtShake)
		end
	elseif kind == "Windup" then
		local target = payload.Target
		if target then
			local highlight = Instance.new("Highlight")
			highlight.Adornee = target
			highlight.FillColor, highlight.OutlineColor = Color3.fromRGB(150, 0, 20), Color3.fromRGB(255, 40, 60)
			highlight.FillTransparency, highlight.OutlineTransparency = 1, 1
			highlight.Parent = effects
			TweenService:Create(highlight, TweenInfo.new(payload.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { FillTransparency = 0.35, OutlineTransparency = 0 }):Play()
			Debris:AddItem(highlight, payload.Time + 0.05)
		end
	end
end

function CombatController.Start()
	action = Net.Get("CombatAction")
	Net.Get("CombatEvent"):Connect(onEvent)
	effects.Parent = workspace

	local screen = UiPack.Screen("Combat", 5)
	buildEdges(screen)
	buildBars(screen)
	buildInput(screen)

	RunService:BindToRenderStep("CombatShake", Enum.RenderPriority.Camera.Value + 1, function(dt)
		if shake > 0.001 then
			local r = math.rad(shake)
			camera.CFrame *= CFrame.Angles((math.random() - 0.5) * r, (math.random() - 0.5) * r, (math.random() - 0.5) * r * 0.5)
			shake *= math.exp(-dt * 14)
		end
		updateBars()
	end)
end

return CombatController
