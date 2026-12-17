--[[
	hud_cover.lua — the HUD-cover check (kit references/frontpage-gameplay-study-2026-11-03.md: front-page HUDs cover
	~8-10 % of the screen at rest). Run with the Roblox_Studio MCP execute_luau on the CLIENT during a playtest, with no
	window open. Paste this file's text into execute_luau (the client cannot make HTTP requests, so it cannot be loadstring-fetched).

	It unions the screen boxes of every visible, non-transparent leaf GuiObject in the player's enabled ScreenGuis on a
	coarse grid (so overlaps count once) and returns the covered share plus the biggest pieces. PASS <= Limit.
	Ignores Roblox's own topbar (CoreGui) and full-screen invisible frames.
]]
local Limit = 0.10
local Cell = 8 -- px grid

local player = game:GetService("Players").LocalPlayer
local cam = workspace.CurrentCamera
local view = cam.ViewportSize
local cols, rows = math.ceil(view.X / Cell), math.ceil(view.Y / Cell)
local grid = {}
local pieces = {}

local function drawn(gui: GuiObject): boolean
	if gui:IsA("TextLabel") or gui:IsA("TextButton") then
		return gui.TextTransparency < 1 or gui.BackgroundTransparency < 1
	elseif gui:IsA("ImageLabel") or gui:IsA("ImageButton") then
		return gui.ImageTransparency < 1 or gui.BackgroundTransparency < 1
	end
	return gui.BackgroundTransparency < 1
end

local function shown(gui: Instance): boolean
	local node = gui
	while node and not node:IsA("ScreenGui") do
		if node:IsA("GuiObject") and not node.Visible then
			return false
		end
		node = node.Parent
	end
	return node ~= nil and node.Enabled
end

-- the on-screen box: clipped by every ClipsDescendants ancestor (pack buttons clip oversized background art)
local function box(gui: GuiObject): (Vector2, Vector2)
	local lo, hi = gui.AbsolutePosition, gui.AbsolutePosition + gui.AbsoluteSize
	local node = gui.Parent
	while node and not node:IsA("ScreenGui") do
		if node:IsA("GuiObject") and node.ClipsDescendants then
			lo = Vector2.new(math.max(lo.X, node.AbsolutePosition.X), math.max(lo.Y, node.AbsolutePosition.Y))
			local far = node.AbsolutePosition + node.AbsoluteSize
			hi = Vector2.new(math.min(hi.X, far.X), math.min(hi.Y, far.Y))
		end
		node = node.Parent
	end
	return lo, Vector2.new(math.max(0, hi.X - lo.X), math.max(0, hi.Y - lo.Y))
end

for _, d in player.PlayerGui:GetDescendants() do
	if d:IsA("GuiObject") and shown(d) and drawn(d) then
		local p, s = box(d)
		local share = (s.X * s.Y) / (view.X * view.Y)
		if share > 0 and share < 0.9 then
			local x0, y0 = math.max(0, math.floor(p.X / Cell)), math.max(0, math.floor(p.Y / Cell))
			local x1, y1 = math.min(cols - 1, math.floor((p.X + s.X) / Cell)), math.min(rows - 1, math.floor((p.Y + s.Y) / Cell))
			for x = x0, x1 do
				for y = y0, y1 do
					grid[y * cols + x] = true
				end
			end
			table.insert(pieces, { Name = d:GetFullName():gsub("^.-PlayerGui%.", ""), Share = share })
		end
	end
end

local covered = 0
for _ in grid do
	covered += 1
end
local share = covered / (cols * rows)
table.sort(pieces, function(a, b)
	return a.Share > b.Share
end)
local lines = { string.format("HUD cover %.1f%% (limit %d%%) %s", share * 100, Limit * 100, if share <= Limit then "PASS" else "FAIL") }
for i = 1, math.min(8, #pieces) do
	table.insert(lines, string.format("  %.1f%%  %s", pieces[i].Share * 100, pieces[i].Name))
end
return table.concat(lines, "\n")
