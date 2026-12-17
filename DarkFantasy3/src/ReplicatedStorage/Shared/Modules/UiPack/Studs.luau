--[[
	UiPack/Studs — every tiled stud texture on screen (UiPackConfig.Studs.Images) gets SQUARE tiles of one size, set in
	pixels from the viewport height (Preston 2026-11-04: "crack down on that studs texture to always be scaled correctly
	with ui ... properly square like and never too small"). The pack's own TileSize is a scale of its template frame, so a
	skinned frame of another shape (UiPack.Skin rows, wells) got squashed, tiny studs. Runs on its own once required on
	the client (UiPack init); world guis (SurfaceGui / BillboardGui) keep the pack's values.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.UiPackConfig).Studs

local Studs = {}

local tiles = setmetatable({}, { __mode = "k" }) -- ImageLabel -> true
local stud = Config.Min -- px per stud

local function fit(image: ImageLabel)
	local px = stud * Config.Images[image.Image]
	image.TileSize = UDim2.fromOffset(px, px)
end

local function added(gui: Instance)
	if gui:IsA("ImageLabel") and gui.ScaleType == Enum.ScaleType.Tile and Config.Images[gui.Image]
		and not gui:FindFirstAncestorWhichIsA("SurfaceGui") and not gui:FindFirstAncestorWhichIsA("BillboardGui") then
		tiles[gui] = true
		fit(gui)
	end
end

local function resize()
	stud = math.max(Config.Min, math.round(Workspace.CurrentCamera.ViewportSize.Y * Config.Share))
	for image in tiles do
		fit(image)
	end
end

function Studs.Start()
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	-- the startup camera reports a tiny viewport and is then replaced: follow CurrentCamera, re-hook its ViewportSize
	local hook
	local function watch()
		if hook then
			hook:Disconnect()
		end
		hook = Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(resize)
		resize()
	end
	Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watch)
	watch()
	gui.DescendantAdded:Connect(added)
	for _, d in gui:GetDescendants() do
		added(d)
	end
end

return Studs
