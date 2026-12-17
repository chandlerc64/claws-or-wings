--[[
	InventoryGui — EDIT-TIME builder of StarterGui[InventoryConfig.GuiName], the GUI InventoryController drives.
	Run it in Studio Edit mode (execute_luau / command bar) after the first push and after editing
	InventoryConfig.Tabs / Look; it replaces the old GUI. The module and the config are CLONED because the
	command context keeps a stale require cache after a push:
		require(game.ServerStorage.DevTools.InventoryGui:Clone()).Build()
	Layout: a hotbar of plain dark squares along the bottom, and above it a panel as wide as the hotbar with the
	tab buttons hanging off its left side, a title / count / search row and one card grid (the tabs filter it).
	Sizes here are placeholders: InventoryController lays everything out from InventoryConfig.Layout.
	Templates.HotbarSlot / Templates.ItemCard (hidden) are cloned for every slot / card. Never name a child of
	a GuiButton "Selected" (the bool property shadows it).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig:Clone())
local Look = Config.Look

local InventoryGui = {}

local FONT = Font.fromEnum(Look.Font)

local function make(class, props, children)
	local thing = Instance.new(class)
	for key, value in props do
		if key ~= "Parent" then
			thing[key] = value
		end
	end
	for _, child in children or {} do
		child.Parent = thing
	end
	thing.Parent = props.Parent
	return thing
end

local function corner(scale)
	return make("UICorner", { CornerRadius = UDim.new(scale, 0) })
end

local function stroke(thickness, name)
	return make("UIStroke", { Name = name or "UIStroke", Color = Color3.new(0, 0, 0), Thickness = thickness, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual })
end

local function text(name, props)
	props.Name = name
	props.BackgroundTransparency = 1
	props.FontFace = props.FontFace or FONT
	props.TextScaled = true
	props.TextColor3 = props.TextColor3 or Color3.new(1, 1, 1)
	props.Text = props.Text or ""
	return make("TextLabel", props, { stroke(1) })
end

-- The dark square both templates share; "Outline" is the white equipped outline.
local function square(name, children)
	local base = { corner(0.08), make("UIStroke", { Name = "Outline", Color = Color3.new(1, 1, 1), Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Enabled = false }) }
	for _, child in children do
		table.insert(base, child)
	end
	return make("ImageButton", { Name = name, Image = "", AutoButtonColor = false, BackgroundColor3 = Look.Slot, BackgroundTransparency = Look.SlotAlpha, BorderSizePixel = 0, Size = UDim2.fromOffset(60, 60), Visible = false }, base)
end

local function grid(name, visible)
	return make("ScrollingFrame", {
		Name = name, Visible = visible, BackgroundTransparency = 1, BorderSizePixel = 0,
		Position = UDim2.fromScale(0.025, 0.2), Size = UDim2.fromScale(0.95, 0.77),
		CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y, ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 6, ScrollBarImageColor3 = Color3.fromRGB(200, 200, 200),
	}, {
		make("UIGridLayout", {
			Name = "Grid", CellSize = UDim2.fromOffset(90, 90), CellPadding = UDim2.fromOffset(Config.Card.Gap, Config.Card.Gap),
			HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder,
		}),
		make("UIPadding", { PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 4) }),
	})
end

function InventoryGui.Build(): string
	local old = StarterGui:FindFirstChild(Config.GuiName)
	if old then
		old:Destroy()
	end

	local gui = make("ScreenGui", { Name = Config.GuiName, ResetOnSpawn = false, IgnoreGuiInset = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, DisplayOrder = Look.DisplayOrder })

	make("Frame", { Name = "hotBar", Parent = gui, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -Config.Layout.Bottom), Size = UDim2.fromOffset(460, 46) }, {
		make("UIGridLayout", { Name = "Grid", CellSize = UDim2.fromOffset(60, 60), CellPadding = UDim2.fromOffset(5, 5), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.Name }),
	})

	-- Sizes / positions here are placeholders: InventoryController lays these out from Config.Layout.
	local inventory = make("Frame", { Name = "Inventory", Parent = gui, Visible = false, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -60), Size = UDim2.fromOffset(460, 250) })

	local tabs = make("Frame", { Name = "Tabs", Parent = inventory, BackgroundTransparency = 1, Position = UDim2.fromOffset(-51, 0), Size = UDim2.new(0, 46, 1, 0) }, {
		make("UIListLayout", { Padding = UDim.new(0, Config.Layout.Gap), SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	for order, tab in Config.Tabs do
		make("ImageButton", { Name = tab.Name, Parent = tabs, LayoutOrder = order, Image = "", AutoButtonColor = false, BackgroundColor3 = Look.Slot, BackgroundTransparency = Look.SlotAlpha, BorderSizePixel = 0, Size = UDim2.fromScale(1, 1) }, {
			make("UIAspectRatioConstraint", { AspectRatio = 1 }),
			corner(0.1),
			make("UIStroke", { Name = "Outline", Color = Color3.new(1, 1, 1), Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Enabled = order == 1 }),
			text("Label", { Text = tab.Name, Position = UDim2.fromScale(0.06, 0.04), Size = UDim2.fromScale(0.88, 0.24) }),
			make("ImageLabel", { Name = "Icon", Image = tab.Icon or "", BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.32), Size = UDim2.fromScale(0.62, 0.62) }),
		})
	end

	make("Frame", { Name = "Panel", Parent = inventory, BackgroundColor3 = Look.Panel, BackgroundTransparency = Look.PanelAlpha, BorderSizePixel = 0, Position = UDim2.fromScale(0, 0), Size = UDim2.fromScale(1, 1) }, {
		corner(0.03),
		text("Title", { Text = Config.Tabs[1].Name, TextColor3 = Look.Title, TextXAlignment = Enum.TextXAlignment.Left, Position = UDim2.fromScale(0.025, 0.025), Size = UDim2.fromScale(0.5, 0.085) }),
		text("Count", { Text = Config.CountText:format(Config.Tabs[1].Name, 0), TextXAlignment = Enum.TextXAlignment.Left, Position = UDim2.fromScale(0.025, 0.11), Size = UDim2.fromScale(0.5, 0.06) }),
		make("TextBox", {
			Name = "SearchBox", Text = "", PlaceholderText = "search", PlaceholderColor3 = Color3.fromRGB(150, 150, 150), TextColor3 = Color3.new(1, 1, 1),
			FontFace = FONT, TextScaled = true, TextXAlignment = Enum.TextXAlignment.Left, ClearTextOnFocus = false,
			BackgroundColor3 = Color3.fromRGB(40, 40, 40), BackgroundTransparency = 0.4, BorderSizePixel = 0,
			AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(0.975, 0.03), Size = UDim2.fromScale(0.2, 0.075),
		}, { corner(0.25), make("UIPadding", { PaddingLeft = UDim.new(0.06, 0), PaddingTop = UDim.new(0.12, 0), PaddingBottom = UDim.new(0.12, 0) }) }),
		grid("ItemGrid", true),
	})

	make("Folder", { Name = "Templates", Parent = gui }, {
		square("HotbarSlot", {
			text("Number", { Text = "1", TextXAlignment = Enum.TextXAlignment.Left, Position = UDim2.fromScale(0.07, 0.03), Size = UDim2.fromScale(0.3, 0.24), ZIndex = 3 }),
			make("ImageLabel", { Name = "Icon", BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromScale(0.8, 0.8), Visible = false }),
			text("Title", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.55), Size = UDim2.fromScale(0.9, 0.36), Visible = false, ZIndex = 2 }),
			text("Amount", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromScale(0.7, 0.34), ZIndex = 3 }),
		}),
		square("ItemCard", {
			make("ImageLabel", { Name = "Icon", BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.05), Size = UDim2.fromScale(0.74, 0.6), Visible = false }),
			text("Title", { Position = UDim2.fromScale(0.04, 0.66), Size = UDim2.fromScale(0.92, 0.15), ZIndex = 2 }),
			text("Sub", { Position = UDim2.fromScale(0.08, 0.81), Size = UDim2.fromScale(0.84, 0.13), ZIndex = 2 }),
			text("Amount", { TextXAlignment = Enum.TextXAlignment.Right, AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(0.94, 0.04), Size = UDim2.fromScale(0.4, 0.17), ZIndex = 3 }),
		}),
	})

	gui.Parent = StarterGui
	return "built " .. gui:GetFullName()
end

return InventoryGui
