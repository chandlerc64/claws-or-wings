--[[
	WorldLabelController — sizes every "WorldLabel" billboard (WorldLabel module) in screen pixels
	each frame as if it were a real sign of WorldSize studs, but measured from no closer than its
	Near distance: far away it shrinks like an object in the world, up close it stops growing.
	Per-frame cost (Steal A Halloween Egg + +1 Log Rolling perf passes): the tagged set and its attributes are kept
	from signals (no GetTagged / GetAttribute per frame), labels behind the camera are skipped, and Size is only
	written when it moves by a pixel (a Size write re-lays out the whole billboard).
]]
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local WorldLabel = require(ReplicatedStorage.Shared.Modules.WorldLabel)

local WorldLabelController = {}

local labels: { [BillboardGui]: { Size: Vector2?, Near: number, Shown: Vector2? } } = {} -- the tagged billboards

local function track(gui: Instance)
	if gui:IsA("BillboardGui") then
		local entry = { Size = gui:GetAttribute("WorldSize"), Near = gui:GetAttribute("Near") or 0 }
		labels[gui] = entry
		gui:GetAttributeChangedSignal("WorldSize"):Connect(function()
			entry.Size = gui:GetAttribute("WorldSize")
		end)
		gui:GetAttributeChangedSignal("Near"):Connect(function()
			entry.Near = gui:GetAttribute("Near") or 0
		end)
	end
end

local function place(gui: BillboardGui): Vector3?
	local adornee = gui.Adornee or gui.Parent
	if adornee and adornee:IsA("BasePart") then
		return adornee.Position + gui.StudsOffsetWorldSpace
	elseif adornee and adornee:IsA("Attachment") then
		return adornee.WorldPosition + gui.StudsOffsetWorldSpace
	end
	return nil
end

local function update()
	local camera = workspace.CurrentCamera
	local view = camera.CFrame
	-- Pixels one stud covers at 1 stud away; divide by distance for any other distance.
	local pxPerStud = camera.ViewportSize.Y / (2 * math.tan(math.rad(camera.FieldOfView) / 2))
	for gui, entry in labels do
		local size = entry.Size
		local at = size and gui.Enabled and place(gui)
		if at then
			local distance = (at - view.Position).Magnitude
			local behind = view:PointToObjectSpace(at).Z > math.max(size.X, size.Y)
			if distance <= gui.MaxDistance and not behind then
				local scale = pxPerStud / math.max(distance, entry.Near)
				local px = Vector2.new(size.X * scale, size.Y * scale)
				if not entry.Shown or math.abs(px.X - entry.Shown.X) >= 1 or math.abs(px.Y - entry.Shown.Y) >= 1 then
					entry.Shown = px
					gui.Size = UDim2.fromOffset(px.X, px.Y)
				end
			end
		end
	end
end

function WorldLabelController.Start()
	for _, gui in CollectionService:GetTagged(WorldLabel.Tag) do
		track(gui)
	end
	CollectionService:GetInstanceAddedSignal(WorldLabel.Tag):Connect(track)
	CollectionService:GetInstanceRemovedSignal(WorldLabel.Tag):Connect(function(gui)
		labels[gui] = nil
	end)
	Scheduler.Bind("WorldLabels", "Frame", update)
end

return WorldLabelController
