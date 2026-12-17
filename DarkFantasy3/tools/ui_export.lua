--[[
	ui_export.lua — serialises a GUI tree (default StarterGui.GameUI, the GameUI pack) to JSON and
	POSTs it to the sync server (tools/sync.js, /assets/<Out>), so the pack lives on disk as
	assets/ui/<Name>.json and can be rebuilt anywhere with tools/ui_import.lua.

	Run from execute_luau in Edit mode (HttpEnabled toggled on, PlaceId guard first):
	  loadstring(Http:GetAsync("http://127.0.0.1:34990/ui_export.lua?" .. tick()))()({
	      Port = 34991, Root = game.StarterGui.GameUI, Out = "ui/GameUI.json" })

	Format (one node per instance):
	  { C = ClassName, N = Name, P = { [prop] = value }, A = { [attr] = value }, T = { tags }, K = { children } }
	Only properties that differ from a fresh Instance.new(ClassName) are written (ReflectionService lists the
	serialised ones writable without a capability: Permits.Write is an empty SecurityCapabilities).
	Values are JSON scalars or tagged arrays: { "C3", r, g, b } Color3,
	{ "U", s, o } UDim, { "U2", xs, xo, ys, yo } UDim2, { "V2", x, y }, { "V3", x, y, z }, { "R", x0, y0, x1, y1 } Rect,
	{ "E", EnumType, Name }, { "F", family, weight, style }, { "CS", t, r, g, b, ... } ColorSequence,
	{ "NS", t, v, e, ... } NumberSequence, { "NR", min, max }, { "CT", uri } Content.
]]
local Http = game:GetService("HttpService")
local Reflection = game:GetService("ReflectionService")
local Collection = game:GetService("CollectionService")

local SKIP = { Name = true, Parent = true, Archivable = true }

local function encode(v)
	local t = typeof(v)
	if t == "boolean" or t == "number" or t == "string" then
		return v
	elseif t == "Color3" then
		return { "C3", v.R, v.G, v.B }
	elseif t == "UDim" then
		return { "U", v.Scale, v.Offset }
	elseif t == "UDim2" then
		return { "U2", v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset }
	elseif t == "Vector2" then
		return { "V2", v.X, v.Y }
	elseif t == "Vector3" then
		return { "V3", v.X, v.Y, v.Z }
	elseif t == "Rect" then
		return { "R", v.Min.X, v.Min.Y, v.Max.X, v.Max.Y }
	elseif t == "EnumItem" then
		return { "E", tostring(v.EnumType), v.Name }
	elseif t == "Font" then
		return { "F", v.Family, v.Weight.Name, v.Style.Name }
	elseif t == "ColorSequence" then
		local out = { "CS" }
		for _, k in v.Keypoints do
			table.insert(out, k.Time)
			table.insert(out, k.Value.R)
			table.insert(out, k.Value.G)
			table.insert(out, k.Value.B)
		end
		return out
	elseif t == "NumberSequence" then
		local out = { "NS" }
		for _, k in v.Keypoints do
			table.insert(out, k.Time)
			table.insert(out, k.Value)
			table.insert(out, k.Envelope)
		end
		return out
	elseif t == "NumberRange" then
		return { "NR", v.Min, v.Max }
	elseif t == "Content" then
		return { "CT", v.Uri or "" }
	end
	return nil
end

local propsOf, defaults = {}, {}
local function writable(class: string)
	if not propsOf[class] then
		local list = {}
		for _, p in Reflection:GetPropertiesOfClass(class) do
			local w = p.Permits and p.Permits.Write
			if p.Serialized and w ~= nil and tostring(w) == "" and not SKIP[p.Name] and p.Type.EngineType ~= "RefType" then
				table.insert(list, p.Name)
			end
		end
		propsOf[class], defaults[class] = list, Instance.new(class)
	end
	return propsOf[class], defaults[class]
end

local skipped = {}
local function node(inst: Instance)
	local list, default = writable(inst.ClassName)
	local props = {}
	for _, name in list do
		local ok, value = pcall(function()
			return (inst :: any)[name]
		end)
		if ok and value ~= (default :: any)[name] then
			local enc = encode(value)
			if enc == nil then
				skipped[inst.ClassName .. "." .. name] = typeof(value)
			else
				props[name] = enc
			end
		end
	end
	local attrs = {}
	for k, v in inst:GetAttributes() do
		attrs[k] = encode(v)
	end
	local kids = {}
	for _, child in inst:GetChildren() do
		table.insert(kids, node(child))
	end
	local tags = Collection:GetTags(inst)
	return { C = inst.ClassName, N = inst.Name, P = props, A = if next(attrs) then attrs else nil,
		T = if #tags > 0 then tags else nil, K = if #kids > 0 then kids else nil }
end

return function(opts)
	local tree = node(opts.Root)
	local json = Http:JSONEncode(tree)
	Http:PostAsync(("http://127.0.0.1:%d/assets/%s"):format(opts.Port, opts.Out), json, Enum.HttpContentType.TextPlain)
	local miss = {}
	for k, t in skipped do
		table.insert(miss, k .. ":" .. t)
	end
	return ("exported %s (%d bytes); unsupported: %s"):format(opts.Out, #json, table.concat(miss, ", "))
end
