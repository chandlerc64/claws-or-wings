--[[
	diff.lua - Studio <-> disk diff for the push.js mapping. Served by serve.js, talks to sync.js.
	Run from execute_luau (Edit mode, HttpEnabled on - see tools/PUSH.md):

		loadstring(Http:GetAsync("http://127.0.0.1:<servePort>/diff.lua?" .. tick()))()({
			Port = <syncPort>,     -- sync.js
			Only = nil,            -- optional { "Name", "Folder/Name" } like push.js arguments
			Pull = nil,            -- true = write EVERY changed/studio-only script to disk,
			                       -- or { "<src path>", ... } = only those (paths as printed below)
		})

	Returns lines:  CHANGED <path> | STUDIO_ONLY <path> | MISSING_IN_STUDIO <path> | PULLED <path> | SAME <n>
	STUDIO_ONLY covers scripts under the folders src/ already writes to (e.g. ReplicatedStorage/Shared).
]]
local Http = game:GetService("HttpService")

local function norm(s: string): string
	return (string.gsub(s, "\r\n", "\n"))
end

-- src path -> (segments of the instance path, class)
local function parse(rel: string)
	local segs = string.split(rel, "/")
	local base = table.remove(segs)
	local name, kind = string.match(base, "^(.-)%.?(%a*)%.luau?$")
	if kind ~= "server" and kind ~= "client" then
		name, kind = string.match(base, "^(.-)%.luau?$"), ""
	end
	if name ~= "init" then
		table.insert(segs, name)
	end
	local cls = kind == "server" and "Script" or kind == "client" and "LocalScript" or "ModuleScript"
	return segs, cls
end

local function find(segs: { string }): Instance?
	local node: Instance? = game:FindFirstChild(segs[1]) or game:GetService(segs[1])
	for i = 2, #segs do
		node = node and node:FindFirstChild(segs[i])
	end
	return node
end

-- Instance -> src path (inverse of parse; a script with script descendants becomes Name/init.*)
local function pathOf(inst: Instance): string
	local segs = {}
	local node = inst
	while node and node ~= game do
		table.insert(segs, 1, node.Name)
		node = node.Parent
	end
	local suffix = if inst:IsA("LocalScript") then ".client.luau" elseif inst:IsA("Script") then ".server.luau" else ".luau"
	local hasKids = false
	for _, d in inst:GetDescendants() do
		hasKids = hasKids or d:IsA("LuaSourceContainer")
	end
	if hasKids then
		return table.concat(segs, "/") .. "/init" .. suffix
	end
	return table.concat(segs, "/") .. suffix
end

local function wanted(only, segs)
	if not only then
		return true
	end
	local full = "/" .. table.concat(segs, "/")
	for _, o in only do
		if o == segs[#segs] or string.sub(full, -#o - 1) == "/" .. o then
			return true
		end
	end
	return false
end

return function(opts)
	local base = "http://127.0.0.1:" .. opts.Port
	local files = Http:JSONDecode(Http:GetAsync(base .. "/list?" .. tick()))
	local out, same, seen, roots, pull = {}, 0, {}, {}, {}
	local function shouldPull(rel)
		return opts.Pull == true or (type(opts.Pull) == "table" and table.find(opts.Pull, rel) ~= nil)
	end
	local function url(rel)
		local parts = {}
		for _, p in string.split(rel, "/") do
			table.insert(parts, (string.gsub(Http:UrlEncode(p), "%+", "%%20")))
		end
		return base .. "/src/" .. table.concat(parts, "/")
	end
	local function doPull(rel, src)
		Http:PostAsync(url(rel), src, Enum.HttpContentType.TextPlain)
		table.insert(pull, "PULLED " .. rel)
	end
	for _, rel in files do
		if not string.match(rel, "%.luau?$") then
			continue
		end
		local segs, cls = parse(rel)
		roots[segs[1] .. "/" .. (segs[2] or "")] = { segs[1], segs[2] }
		if not wanted(opts.Only, segs) then
			continue
		end
		local inst = find(segs)
		if not inst or inst.ClassName ~= cls then
			table.insert(out, "MISSING_IN_STUDIO " .. rel)
			continue
		end
		seen[inst] = true
		local disk = norm(Http:GetAsync(url(rel) .. "?" .. tick()))
		if disk == norm((inst :: any).Source) then
			same += 1
		else
			table.insert(out, "CHANGED " .. rel)
			if shouldPull(rel) then
				doPull(rel, (inst :: any).Source)
			end
		end
	end
	for _, root in roots do
		local container = root[2] and find(root)
		for _, d in if container then container:GetDescendants() else {} do
			if d:IsA("LuaSourceContainer") and not seen[d] and wanted(opts.Only, string.split(d:GetFullName(), ".")) then
				local rel = pathOf(d)
				table.insert(out, "STUDIO_ONLY " .. rel)
				if shouldPull(rel) then
					doPull(rel, (d :: any).Source)
				end
			end
		end
	end
	table.sort(out)
	table.move(pull, 1, #pull, #out + 1, out)
	table.insert(out, "SAME " .. same)
	return table.concat(out, "\n")
end
