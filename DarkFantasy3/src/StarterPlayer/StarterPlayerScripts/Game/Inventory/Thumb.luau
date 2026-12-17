--[[
	Thumb — the picture on an inventory slot / card: the kind's Icon(tool) image when it gives one (a pre-rendered
	icon is far cheaper than a live viewport: Steal A Halloween Egg's pet icons), else a ViewportFrame of the model
	the kind gives (InventoryKinds Model(tool)), turned and framed by InventoryConfig.Thumb (a kind may set its own Pitch).
	  Thumb.Make(parent, tool, kind, props) -> ImageLabel | ViewportFrame?   nil = the kind has no picture for it
	  Thumb.Release(view)                                       unparents it into the pool (never destroyed)
	Each item's viewport is built ONCE: slots come and go (respawns, drags) but thumbs are pooled by
	ThumbKey(tool) (default "<Kind>:<Tool.Name>").
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)
local UiCore = require(ReplicatedStorage.Shared.Modules.UiCore)

local Thumb = {}

local pool: { [string]: { GuiObject } } = {}

local function keyOf(tool: Tool, kind): string
	if kind and kind.ThumbKey then
		return kind.ThumbKey(tool)
	end
	return tostring(tool:GetAttribute("Kind")) .. ":" .. tool.Name
end

function Thumb.Release(view: GuiObject)
	local key = view:GetAttribute("ThumbKey")
	view.Parent = nil
	pool[key] = pool[key] or {}
	table.insert(pool[key], view)
end

function Thumb.Make(parent: Instance, tool: Tool, kind, props)
	local key = keyOf(tool, kind)
	local free = pool[key] and table.remove(pool[key])
	if free then
		for name, value in props do
			free[name] = value
		end
		free.ImageTransparency = 0
		free.Parent = parent
		return free
	end
	props.Name = "Thumb"
	props.BackgroundTransparency = 1
	props.Parent = parent
	local icon = kind and kind.Icon and kind.Icon(tool)
	if icon then
		props.Image = icon
		props.ScaleType = Enum.ScaleType.Fit
		local image = UiCore.Make("ImageLabel", props)
		image:SetAttribute("ThumbKey", key)
		return image
	end
	local model = kind and kind.Model and kind.Model(tool)
	if not model then
		return nil
	end
	local T = Config.Thumb
	props.Ambient, props.LightColor, props.LightDirection = T.Ambient, T.Light, T.LightDirection
	local view = UiCore.Make("ViewportFrame", props)
	view:SetAttribute("ThumbKey", key)
	for _, item in model:GetDescendants() do
		if item:IsA("ParticleEmitter") or item:IsA("Light") or item:IsA("Beam") or item:IsA("Trail") then
			item:Destroy()
		end
	end
	local pitch = math.rad(kind.Pitch or T.Pitch)
	local dir = Vector3.new(0, math.sin(pitch), -math.cos(pitch))
	local look = CFrame.lookAt(dir, Vector3.zero)
	local tanV = math.tan(math.rad(T.Fov / 2))
	-- the distance at which every bounding-box corner is in view, for a model turned by yaw
	local function needAt(yaw: number): number
		model:PivotTo(CFrame.Angles(0, math.rad(yaw), 0))
		local box, size = model:GetBoundingBox()
		local need = 0
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					-- from the box centre: the model is centred on the origin before the camera is placed (a pivot at
					-- the tail framed snails from twice as far, half size in the slot, Race Your Snail 2026-11-04)
					local v = box:PointToWorldSpace(size * 0.5 * Vector3.new(sx, sy, sz)) - box.Position
					local side = math.max(math.abs(v:Dot(look.RightVector)), math.abs(v:Dot(look.UpVector)))
					need = math.max(need, v:Dot(dir) + side / tanV)
				end
			end
		end
		return need
	end
	local yaw = T.Yaw
	local need = needAt(yaw)
	local turned = needAt(yaw + 90)
	if need > turned / T.SideRatio then
		yaw += 90
		need = turned
	end
	model:PivotTo(CFrame.Angles(0, math.rad(yaw), 0))
	local box = model:GetBoundingBox()
	model:PivotTo(CFrame.new(-box.Position) * model:GetPivot()) -- centred on the origin
	model.Parent = view
	local camera = UiCore.Make("Camera", { FieldOfView = T.Fov, Parent = view })
	camera.CFrame = CFrame.lookAt(dir * need / T.Margin, Vector3.zero)
	view.CurrentCamera = camera
	return view
end

return Thumb
