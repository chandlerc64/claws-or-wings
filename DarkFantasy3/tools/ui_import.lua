--[[
	ui_import.lua — rebuilds a GUI tree from a tools/ui_export.lua JSON (assets/ui/<Name>.json, served by
	tools/sync.js at /assets/<path>) into `Parent` as `Name`, replacing an existing instance of that name.
	This is how the GameUI pack (assets/ui/GameUI.json, the source of truth on disk) becomes the
	runtime template store ReplicatedStorage.UiPack that Shared/Modules/UiPack clones from.

	Run from execute_luau in Edit mode (HttpEnabled toggled on, PlaceId guard first):
	  loadstring(Http:GetAsync("http://127.0.0.1:34990/ui_import.lua?" .. tick()))()({
	      Port = 34991, In = "ui/GameUI.json", Parent = game.ReplicatedStorage, Name = "UiPack" })
	Builds outside the DataModel, then parents once (yields every Chunk instances so Studio stays live).
]]
local Http = game:GetService("HttpService")
local Collection = game:GetService("CollectionService")

local CHUNK = 400

local function decode(v)
	if type(v) ~= "table" then
		return v
	end
	local t = v[1]
	if t == "C3" then
		return Color3.new(v[2], v[3], v[4])
	elseif t == "U" then
		return UDim.new(v[2], v[3])
	elseif t == "U2" then
		return UDim2.new(v[2], v[3], v[4], v[5])
	elseif t == "V2" then
		return Vector2.new(v[2], v[3])
	elseif t == "V3" then
		return Vector3.new(v[2], v[3], v[4])
	elseif t == "R" then
		return Rect.new(v[2], v[3], v[4], v[5])
	elseif t == "E" then
		return (Enum :: any)[v[2]][v[3]]
	elseif t == "F" then
		return Font.new(v[2], (Enum.FontWeight :: any)[v[3]], (Enum.FontStyle :: any)[v[4]])
	elseif t == "CS" then
		local keys = {}
		for i = 2, #v, 4 do
			table.insert(keys, ColorSequenceKeypoint.new(v[i], Color3.new(v[i + 1], v[i + 2], v[i + 3])))
		end
		return ColorSequence.new(keys)
	elseif t == "NS" then
		local keys = {}
		for i = 2, #v, 3 do
			table.insert(keys, NumberSequenceKeypoint.new(v[i], v[i + 1], v[i + 2]))
		end
		return NumberSequence.new(keys)
	elseif t == "NR" then
		return NumberRange.new(v[2], v[3])
	elseif t == "CT" then
		return Content.fromUri(v[2])
	end
	error("unknown value tag " .. tostring(t))
end

local made = 0
local failed = {}

local function build(node, parent: Instance?): Instance
	local inst = Instance.new(node.C)
	inst.Name = node.N
	for prop, value in node.P or {} do
		local ok, err = pcall(function()
			(inst :: any)[prop] = decode(value)
		end)
		if not ok then
			failed[node.C .. "." .. prop] = tostring(err)
		end
	end
	for key, value in node.A or {} do
		inst:SetAttribute(key, decode(value))
	end
	for _, tag in node.T or {} do
		Collection:AddTag(inst, tag)
	end
	for _, child in node.K or {} do
		build(child, inst)
	end
	inst.Parent = parent
	made += 1
	if made % CHUNK == 0 then
		task.wait()
	end
	return inst
end

return function(opts)
	local tree = Http:JSONDecode(Http:GetAsync(("http://127.0.0.1:%d/assets/%s?%d"):format(opts.Port, opts.In, os.time())))
	made = 0
	local root = build(tree, nil)
	root.Name = opts.Name
	local old = opts.Parent:FindFirstChild(opts.Name)
	if old then
		old:Destroy()
	end
	root.Parent = opts.Parent
	local errs = {}
	for k, e in failed do
		table.insert(errs, k .. ": " .. e)
	end
	return ("built %s.%s (%d instances)%s"):format(opts.Parent.Name, opts.Name, made,
		if #errs > 0 then "; failed: " .. table.concat(errs, " | ") else "")
end
