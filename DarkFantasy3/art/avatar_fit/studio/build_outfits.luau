--[[
	build_outfits.luau - build ServerStorage.DF3_Outfits/<Class>/<Item> (layered Accessories) from uploaded assets.
	Run in Studio's command bar / execute_luau, Edit mode, in the place the outfits are for.

	The assets MUST be owned by the place's creator (DF3: Chandler, userId 10093357044). Images and meshes uploaded by
	another account come back "Failure" in DF3 (asset privacy), and their Model asset will not even load
	("Requester does not have permission for Asset").

	1. Upload each export/<Set>/<Item>.fbx as assetType Model and each export/<Set>/T_<Item>_BC.png as Image with the
	   place owner's credentials (studio/upload.sh with UPLOAD_USER + that account's ROBLOX_API_KEY, or the Studio
	   Assistant's open_cloud_invoke on that account's PC). The FBX import keeps the cages: it makes a MeshPart with a
	   WrapLayer (cage + reference mesh), a SurfaceAppearance (N/R/M from the FBX) and the _Att attachment.
	2. Put the ids in ITEMS below: { name, kind, WrapLayer order, Model id, BC image id }.
	3. Run. AvatarService (AvatarConfig.Outfits) wears these on every spawn.
]]
if game.PlaceId ~= 81079930569057 then
	return "WRONG PLACE " .. game.PlaceId
end
local ITEMS = {
	Ironbound = {
		{ "IB_Gambeson", "Shirt", 2, 0, 0 },
		{ "IB_LegPlate", "Pants", 5, 0, 0 },
		{ "IB_Cuirass", "Jacket", 8, 0, 0 },
		{ "IB_Arms", "Sweater", 9, 0, 0 },
		{ "IB_Sabatons", "Shoes", 10, 0, 0 },
		{ "IB_Helm", "Hat", 12, 0, 0 },
	},
	Wizard = {
		{ "WZ_Robe", "Shirt", 3, 0, 0 },
		{ "WZ_BeltKit", "Pants", 6, 0, 0 },
		{ "WZ_Mantle", "Jacket", 8, 0, 0 },
		{ "WZ_Gloves", "Sweater", 9, 0, 0 },
		{ "WZ_Boots", "Shoes", 10, 0, 0 },
		{ "WZ_Hood", "Hat", 12, 0, 0 },
	},
	Rogue = {
		{ "RG_Underlayer", "Shirt", 2, 0, 0 },
		{ "RG_Jerkin", "Jacket", 7, 0, 0 },
		{ "RG_Gear", "Jacket", 8, 0, 0 },
		{ "RG_Arms", "Sweater", 9, 0, 0 },
		{ "RG_Boots", "Shoes", 10, 0, 0 },
		{ "RG_Hood", "Hat", 12, 0, 0 },
	},
}
-- the R15 body attachment each kind rides on, and its AccessoryType (a both-feet item has no type of its own)
local ATT = {
	Shirt = "BodyFrontAttachment",
	Jacket = "BodyFrontAttachment",
	Sweater = "BodyFrontAttachment",
	Pants = "WaistCenterAttachment",
	Shoes = "WaistCenterAttachment",
	Hat = "HatAttachment",
}
local TYPE = { Shirt = "Shirt", Jacket = "Jacket", Sweater = "Sweater", Pants = "Pants", Shoes = "LeftShoe", Hat = "Hat" }

local ServerStorage = game:GetService("ServerStorage")
local root = ServerStorage:FindFirstChild("DF3_Outfits") or Instance.new("Folder")
root.Name = "DF3_Outfits"
root.Parent = ServerStorage
local log = {}
for class, items in ITEMS do
	local folder = root:FindFirstChild(class) or Instance.new("Folder")
	folder.Name = class
	folder:ClearAllChildren()
	folder.Parent = root
	for _, it in items do
		local name, kind, order, modelId, colorId = it[1], it[2], it[3], it[4], it[5]
		local model = game:GetObjects("rbxassetid://" .. modelId)[1]
		local mesh = model:FindFirstChildWhichIsA("MeshPart", true)
		local marker = model:FindFirstChildWhichIsA("Attachment", true)
		local handle = mesh:Clone()
		handle.Name = "Handle"
		for _, c in handle:GetChildren() do
			if c:IsA("Motor6D") or c:IsA("Bone") then
				c:Destroy()
			end
		end
		handle.Anchored = false
		handle.CanCollide = false
		handle.CanQuery = false
		handle.CanTouch = false
		handle.Massless = true
		local wrap = handle:FindFirstChildWhichIsA("WrapLayer")
		wrap.Name = "WrapLayer"
		wrap.Order = order
		handle:FindFirstChildWhichIsA("SurfaceAppearance").ColorMap = "rbxassetid://" .. colorId
		local attachment = Instance.new("Attachment")
		attachment.Name = ATT[kind]
		attachment.CFrame = mesh.CFrame:ToObjectSpace(marker.WorldCFrame)
		attachment.Parent = handle
		local accessory = Instance.new("Accessory")
		accessory.Name = name
		accessory.AccessoryType = Enum.AccessoryType[TYPE[kind]]
		handle.Parent = accessory
		accessory.Parent = folder
		model:Destroy()
		table.insert(log, `{class}/{name} order {order} on {attachment.Name}`)
		task.wait()
	end
end
return table.concat(log, "\n")
