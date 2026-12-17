--[[
	SlotDrag — pressing a Custom Inventory slot. A tap equips / unequips it; a drag carries a ghost
	of it and drops it: onto another item swaps them, onto a blank hotbar slot moves it there, onto
	the backpack panel stores a hotbar item. Over an inventory card it only swaps when dropped right
	on its centre (InventoryConfig.SwapCenter); anywhere else it's simply stored (quick store).
	One pointer flag (not InputObject identity: mouse button and movement are different objects), and
	InputObject positions are in the same space as the GUI's AbsolutePosition (IgnoreGuiInset off).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)

local SlotDrag = {}

local active = nil -- { Slot, Store, Start, Ghost }

local function isPress(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch
end

local function point(input: InputObject): Vector2
	return Vector2.new(input.Position.X, input.Position.Y)
end

function SlotDrag.Attach(slot, store): RBXScriptConnection
	return slot.Frame.InputBegan:Connect(function(input)
		if active == nil and isPress(input) then
			active = { Slot = slot, Store = store, Start = point(input) }
		end
	end)
end

local function makeGhost(slot, gui: ScreenGui): GuiObject
	slot:HideDescription()
	local ghost = slot.Frame:Clone()
	ghost.Size = UDim2.fromOffset(slot.Frame.AbsoluteSize.X, slot.Frame.AbsoluteSize.Y)
	ghost.AnchorPoint = Vector2.new(0.5, 0.5)
	ghost.Active = false
	for _, thing in { ghost, unpack(ghost:GetDescendants()) } do
		if thing:IsA("GuiObject") then
			thing.ZIndex += 50 -- Global ZIndex: lift every layer above the bar and panel
		end
	end
	ghost.Parent = gui
	return ghost
end

-- Dropped right on the middle of that frame (InventoryConfig.SwapCenter)?
local function centered(frame: GuiObject, at: Vector2): boolean
	local offset = at - (frame.AbsolutePosition + frame.AbsoluteSize / 2)
	local reach = frame.AbsoluteSize * Config.SwapCenter
	return math.abs(offset.X) <= reach.X and math.abs(offset.Y) <= reach.Y
end

local function drop(slot, store, at: Vector2)
	if store.ByFrame[slot.Frame] ~= slot then
		return -- the Tool left while it was being dragged
	end
	local parent, position, other = store.DropTarget(at)
	if parent == nil or other == slot then
		return
	end
	if other and parent == "Inventory" and not centered(other.Frame, at) then
		other = nil -- quick store: only a dead-centre drop swaps with a card
	end
	if other then
		if other.Parent == "Inventory" and slot.Parent == "Inventory" then
			return -- the panel is sorted (InventoryKinds Order)
		end
		store.Swap(slot, other)
	elseif parent == "HotBar" then
		store.Move(slot, "HotBar", position)
	elseif slot.Parent == "HotBar" then
		store.Move(slot, "Inventory")
	else
		return
	end
	store.OnRearranged()
end

UserInputService.InputChanged:Connect(function(input)
	if not active or (input.UserInputType ~= Enum.UserInputType.MouseMovement and input.UserInputType ~= Enum.UserInputType.Touch) then
		return
	end
	local at = point(input)
	if not active.Ghost then
		if (at - active.Start).Magnitude < Config.DragStart then
			return
		end
		active.Ghost = makeGhost(active.Slot, active.Store.Ui.Gui)
	end
	local origin = active.Store.Ui.Gui.AbsolutePosition
	active.Ghost.Position = UDim2.fromOffset(at.X - origin.X, at.Y - origin.Y)
end)

UserInputService.InputEnded:Connect(function(input)
	if not active or not isPress(input) then
		return
	end
	local drag = active
	active = nil
	if drag.Ghost then
		drag.Ghost:Destroy()
		drop(drag.Slot, drag.Store, point(input))
	elseif drag.Store.ByFrame[drag.Slot.Frame] == drag.Slot then
		drag.Slot:Toggle()
	end
end)

return SlotDrag
