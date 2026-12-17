--[[
	Attention — makes a HUD button demand to be pressed (AttentionConfig.Looks holds the looks). Pieces, each optional:
	  Rays    a spinning sunbeam behind the button: an ImageLabel SIBLING placed at the button's centre (so it sits behind the
	          button's face), turned by one endless TweenService tween (no per-frame Lua); HideOwn hides the button's own image
	          (a button with still rays baked in); Layers = 2 adds a second, counter-turning sunburst
	  Wiggle  the button's icon (a descendant named "Icon") shakes every Every seconds (a short rotation tween chain)
	  Pulse   the button grows and shrinks endlessly (its BounceScale UIScale, the same one the press feel uses)
	  Badge   the pack's red "!" bubble
	  Ring    a bright rounded outline just outside the button that breathes (a child Frame + UIStroke)
	  local a = Attention.new(button, look)   look = an AttentionConfig.Looks key or a spec table
	  a:Set(on)                               starts off; Set is idempotent
	The button must be centre-anchored (AnchorPoint 0.5, 0.5) so the rays line up with it.
]]
local TweenService = game:GetService("TweenService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.AttentionConfig)
local Device = require(ReplicatedStorage.Shared.Modules.Device)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)

local Attention = {}
Attention.__index = Attention

local function rays(button: GuiObject, R, layer: number): ImageLabel
	local size = button.Size
	local image = Ui.Make("ImageLabel", { Name = button.Name .. "Rays" .. layer, Image = R.Image, ImageColor3 = R.Color, ImageTransparency = R.Transparency,
		BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = button.Position, ZIndex = button.ZIndex - 1, Visible = false,
		Size = UDim2.fromScale(size.X.Scale * R.Size, size.Y.Scale * R.Size), Parent = button.Parent })
	Ui.Make("UIAspectRatioConstraint", { AspectRatio = 1, DominantAxis = Enum.DominantAxis.Height, Parent = image }) -- square, R.Size x the button's height
	return image
end

function Attention.new(button: GuiObject, look)
	local spec = if type(look) == "string" then Config.Looks[look] else look
	local self = setmetatable({ Button = button, Spec = spec, On = false }, Attention)
	self.Layers, self.Spins = {}, {}
	if spec.Rays then
		if spec.Rays.HideOwn then
			(button :: ImageButton).ImageTransparency = 1 -- the button's own still rays: the spinning ones replace them
		end
		button.ZIndex += 2 -- the rays sit between the button and its neighbours (a packed grid would hide them behind the next button)
		for layer = 1, spec.Rays.Layers do -- extra layers turn the other way, offset: a denser, brighter sunburst
			local image = rays(button, spec.Rays, layer)
			image.Rotation = (layer - 1) * 15
			table.insert(self.Layers, image)
			table.insert(self.Spins, TweenService:Create(image, TweenInfo.new(spec.Rays.Period * (1 + (layer - 1) * 0.4), Enum.EasingStyle.Linear,
				Enum.EasingDirection.In, -1), { Rotation = image.Rotation + (if layer % 2 == 1 then 360 else -360) }))
		end
		button:GetPropertyChangedSignal("Visible"):Connect(function()
			for _, image in self.Layers do
				image.Visible = self.On and button.Visible -- hidden with its button (bought offers, tutorial gates)
			end
		end)
	end
	if spec.Badge then
		self.Bubble = UiPack.Badge(button)
		self.Bubble["!"].Text = "!"
	end
	if spec.Ring then
		local R = spec.Ring
		local k = if Device.TouchOnly() then R.Touch else 1 -- px sizes shrink on phones
		self.Ring = Ui.Make("Frame", { Name = "AttentionRing", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Visible = false,
			Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, R.Pad * 2 * k, 1, R.Pad * 2 * k), ZIndex = 50, Parent = button })
		Ui.Make("UICorner", { CornerRadius = UDim.new(0, R.Radius * k), Parent = self.Ring })
		local stroke = Ui.Make("UIStroke", { Color = R.Color, Thickness = math.max(2, R.Thickness * k), Transparency = 0, Parent = self.Ring })
		self.RingTween = TweenService:Create(stroke, TweenInfo.new(R.Period, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Transparency = R.Dim })
	end
	self.Icon = button:FindFirstChild("Icon", true)
	return self
end

function Attention:_wiggle()
	local W, token = self.Spec.Wiggle, self.Token
	task.spawn(function()
		while self.On and self.Token == token do
			task.wait(W.Every)
			for _, angle in { W.Angle, -W.Angle, W.Angle * 0.5, 0 } do
				if not (self.On and self.Token == token) then
					break
				end
				Ui.Tween(self.Icon, W.Time, { Rotation = angle }, Enum.EasingStyle.Sine)
				task.wait(W.Time)
			end
		end
	end)
end

function Attention:Set(on: boolean)
	if on == self.On then
		return
	end
	self.On = on
	self.Token = {}
	local S = self.Spec
	for i, image in self.Layers do
		image.Visible = on and self.Button.Visible
		if on then
			self.Spins[i]:Play()
		else
			self.Spins[i]:Pause()
		end
	end
	if self.Bubble then
		self.Bubble.Visible = on
	end
	if self.Ring then
		self.Ring.Visible = on
		if on then
			self.RingTween:Play()
		else
			self.RingTween:Pause()
		end
	end
	if S.Pulse then
		local scale = Ui.BounceScale(self.Button)
		if self.PulseTween then
			self.PulseTween:Cancel()
			self.PulseTween = nil
		end
		if on then
			self.PulseTween = TweenService:Create(scale, TweenInfo.new(S.Pulse.Period, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
				{ Scale = Ui.Rest(scale) * S.Pulse.Scale })
			self.PulseTween:Play()
		else
			Ui.Tween(scale, 0.15, { Scale = Ui.Rest(scale) })
		end
	end
	if S.Wiggle and self.Icon then
		if on then
			self:_wiggle()
		else
			self.Icon.Rotation = 0
		end
	end
end

return Attention
