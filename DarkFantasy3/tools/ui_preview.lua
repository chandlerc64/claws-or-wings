--[[
	ui_preview.lua — edit-mode preview harness for the pack-built UI (no playtest, no save data touched).
	Clones ReplicatedStorage.Shared and swaps the clone in under the name "Shared" while requiring (so every
	absolute ReplicatedStorage.Shared.* require inside the views loads FRESH code, dodging execute_luau's stale
	require cache), runs `build(require, StarterGui)`, swaps back, and renames every ScreenGui the build added
	to StarterGui "__Probe_<name>_<gui>". A StarterGui.GameUI original (the pack as authored) is disabled;
	Clear() removes every preview.

	  local preview = loadstring(Http:GetAsync("http://127.0.0.1:34990/ui_preview.lua?" .. tick()))()
	  preview.Show("Shop", function(req, root) -- root = StarterGui
	      local ShopView = req("Modules.PackViews.ShopView")
	      local view = ShopView.new({ Window = { Parent = root }, Tabs = ... }, print)
	      view:Open("Passes")
	  end)
	  preview.Clear()
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local Preview = {}

local PREFIX = "__Probe_"

function Preview.Clear()
	for _, holder in { StarterGui, ReplicatedStorage } do
		for _, child in holder:GetChildren() do
			if child.Name:sub(1, #PREFIX) == PREFIX then
				child:Destroy()
			end
		end
	end
	local orig = ReplicatedStorage:FindFirstChild("__SharedOrig")
	if orig then
		local stray = ReplicatedStorage:FindFirstChild("Shared")
		if stray and stray ~= orig then
			stray:Destroy()
		end
		orig.Name = "Shared"
	end
end

function Preview.Show(name: string, build)
	Preview.Clear()
	local shared = ReplicatedStorage.Shared
	local copy = shared:Clone()
	shared.Name = "__SharedOrig"
	copy.Parent = ReplicatedStorage
	local before = {}
	for _, child in StarterGui:GetChildren() do
		before[child] = true
	end
	local ok, err = pcall(function()
		build(function(path: string)
			local node: Instance = copy
			for part in path:gmatch("[^%.]+") do
				node = node:WaitForChild(part, 2) or error("no " .. path)
			end
			return require(node :: ModuleScript)
		end, StarterGui)
	end)
	copy.Name = PREFIX .. "Shared"
	shared.Name = "Shared"
	for _, child in StarterGui:GetChildren() do
		if not before[child] then
			child.Name = PREFIX .. name .. "_" .. child.Name
		end
	end
	local original = StarterGui:FindFirstChild("GameUI") -- only in the place the pack was authored in
	if original then
		original.Enabled = false
	end
	return if ok then "shown " .. name else "ERROR " .. tostring(err)
end

return Preview
