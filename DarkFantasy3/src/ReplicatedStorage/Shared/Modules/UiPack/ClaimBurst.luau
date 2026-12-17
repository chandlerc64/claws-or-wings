--[[
	UiPack/ClaimBurst — the moment a FREE reward is claimed, played on its card. No confetti: confetti is for
	real-money buys only (Celebrate). Numbers: UiPackConfig.Claim. Everything it draws is non-interactive (never
	blocks a click) and gone by ~1.4 s; the card always ends back at its own scale and ZIndex.
	  ClaimBurst.Play(root, card, { Color, Label?, Fly = { { Image, Target? } }?, OnArrive = fn(target, n)? })
	    root   the ScreenGui (or full-screen frame) to draw the "+amount" and the flying icons over
	    card   the claimed card (free or inside a UI layout, e.g. the pack's day grid): it punches (pop + squash on
	           its UIScale), a glow and two counter-rotating ray layers in Color open behind it (behind the whole
	           layout when it is in one, so nothing reflows), and a shine sweeps its face
	    Label  a TextLabel on the card copied as the "+amount" pop (e.g. the card's amount line)
	    Fly    reward icons arcing from the card into each Target (a HUD stat, popped per arrival; UiPack/Celebrate
	           with Claim.Fly, no flash, no confetti). OnArrive(target, n) per landed icon, n = 1, 2... per Target.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local Celebrate = require(script.Parent.Celebrate)
local Core = require(script.Parent.Core)

local ClaimBurst = {}

local C = Config.Claim
local Z = 300
-- A card mid-burst keeps its home ZIndex here, so a second burst never mistakes a lifted ZIndex for the real one.
local homes: { [GuiObject]: { ZIndex: number, Bursts: number } } = {}

local function punch(card: GuiObject)
	local P = C.Punch
	local scale = Ui.BounceScale(card)
	local rest = Ui.Rest(scale)
	Ui.Tween(scale, P.UpTime, { Scale = rest * P.Up }, Enum.EasingStyle.Quad)
	task.delay(P.UpTime, function()
		Ui.Tween(scale, P.DipTime, { Scale = rest * P.Dip }, Enum.EasingStyle.Quad)
		task.delay(P.DipTime, function()
			Ui.Tween(scale, P.Settle, { Scale = rest }, Enum.EasingStyle.Elastic)
		end)
	end)
end

-- Where the art behind a card goes: beside the card, or beside the layout frame holding it (art inside a layout
-- would join it), one ZIndex under it.
local function host(card: GuiObject, z: number): (GuiObject, number)
	local below = card
	while (below.Parent :: Instance):FindFirstChildWhichIsA("UIGridStyleLayout") do
		below = below.Parent :: GuiObject
	end
	return below.Parent :: GuiObject, (if below == card then z else below.ZIndex) - 1
end

-- A square image centred on the card, under it in `parent` (scale units, so a UIScale above is fine).
local function behind(card: GuiObject, parent: GuiObject, image: string, share: number, color: Color3, z: number): ImageLabel
	local box = parent.AbsoluteSize
	local at = card.AbsolutePosition + card.AbsoluteSize / 2 - parent.AbsolutePosition
	local side = math.max(card.AbsoluteSize.X, card.AbsoluteSize.Y) * share
	local art = Ui.Make("ImageLabel", { Name = "ClaimBurst", Image = image, ImageColor3 = color, BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(at.X / box.X, at.Y / box.Y), Size = UDim2.fromScale(0, 0),
		ZIndex = z, Parent = parent })
	art:SetAttribute("Goal", Vector2.new(side / box.X, side / box.Y))
	return art
end

-- Grows the image open (Back), fades it out over look.Time while turning it `spin` degrees, then removes it.
local function open(art: ImageLabel, look, spin: number)
	local goal = art:GetAttribute("Goal")
	art.ImageTransparency = look.Transparency
	Ui.Tween(art, look.Grow, { Size = UDim2.fromScale(goal.X, goal.Y) }, Enum.EasingStyle.Back)
	Ui.Tween(art, look.Time, { ImageTransparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	Ui.Tween(art, look.Time, { Rotation = art.Rotation + spin }, Enum.EasingStyle.Linear)
	task.delay(look.Time, art.Destroy, art)
end

local function glow(card: GuiObject, color: Color3, z: number)
	local R = C.Rays
	local parent, under = host(card, z)
	open(behind(card, parent, Config.Icons.Glow, C.Glow.Size, color, under), C.Glow, 0)
	open(behind(card, parent, Config.Icons.Rays, R.Size, color, under), R, R.Spin)
	local inner = behind(card, parent, Config.Icons.Rays, R.Size * R.Inner, Ui.Lighten(color, R.Lighten), under)
	inner.Rotation = R.Offset
	open(inner, R, -R.Spin)
end

-- A white diagonal band swept across the card face, clipped to the face's own rounded corners.
local function shine(card: GuiObject)
	local S = C.Shine
	local face = Core.Face(card)
	local band = Ui.Make("Frame", { Name = "ClaimShine", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(1, 1, 1),
		BorderSizePixel = 0, ZIndex = S.Z, Parent = face })
	local corner = face:FindFirstChildOfClass("UICorner")
	if corner then
		corner:Clone().Parent = band
	end
	local w = S.Width / 2
	local gradient = Ui.Make("UIGradient", { Rotation = S.Rotation, Offset = Vector2.new(-1, 0), Parent = band,
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5 - w, 1),
			NumberSequenceKeypoint.new(0.5, S.Transparency), NumberSequenceKeypoint.new(0.5 + w, 1), NumberSequenceKeypoint.new(1, 1) }) })
	task.delay(S.Delay, function()
		Ui.Tween(gradient, S.Time, { Offset = Vector2.new(1, 0) }, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
	end)
	task.delay(S.Delay + S.Time, band.Destroy, band)
end

-- The card's amount line, copied over everything: pops at the card centre, rises and fades.
local function amount(root: GuiBase2d, card: GuiObject, label: TextLabel)
	local A = C.Amount
	local at = Celebrate.Centre(root, card)
	local copy = label:Clone()
	copy.Name, copy.AnchorPoint, copy.Rotation, copy.ZIndex = "ClaimAmount", Vector2.new(0.5, 0.5), 0, Z
	copy.Size = UDim2.fromOffset(label.AbsoluteSize.X * A.Scale, label.AbsoluteSize.Y * A.Scale)
	copy.Position = UDim2.fromOffset(at.X, at.Y)
	copy.Parent = root
	Ui.Pop(copy, A.From)
	Ui.Tween(copy, A.Time, { Position = UDim2.fromOffset(at.X, at.Y - card.AbsoluteSize.Y * A.Rise) })
	local fade = A.Time * A.Fade
	task.delay(A.Time - fade, function()
		Ui.Tween(copy, fade, { TextTransparency = 1 })
		for _, item in copy:GetDescendants() do
			if item:IsA("TextLabel") then
				Ui.Tween(item, fade, { TextTransparency = 1 })
			elseif item:IsA("UIStroke") then
				Ui.Tween(item, fade, { Transparency = 1 })
			end
		end
	end)
	task.delay(A.Time, copy.Destroy, copy)
end

function ClaimBurst.Play(root: GuiBase2d, card: GuiObject, opts)
	local home = homes[card] or { ZIndex = card.ZIndex, Bursts = 0 }
	homes[card], home.Bursts = home, home.Bursts + 1
	card.ZIndex = home.ZIndex + C.Z
	glow(card, opts.Color, home.ZIndex)
	punch(card)
	shine(card)
	if opts.Label then
		amount(root, card, opts.Label)
	end
	for _, fly in opts.Fly or {} do
		local landed = 0
		Celebrate.Play(root, { From = card, Images = { fly.Image }, Target = fly.Target, Confetti = false, Flash = false, Tune = C.Fly,
			OnArrive = function()
				landed += 1
				if opts.OnArrive then
					opts.OnArrive(fly.Target, landed)
				end
			end })
	end
	local P = C.Punch
	task.delay(math.max(C.Glow.Time, C.Rays.Time, P.UpTime + P.DipTime + P.Settle), function()
		home.Bursts -= 1
		if home.Bursts == 0 then -- the last burst on this card: its own ZIndex back
			card.ZIndex, homes[card] = home.ZIndex, nil
		end
	end)
end

return ClaimBurst
