--[[ Fix up a bundled Blender model after insert_asset (run in Studio Edit via execute_luau).

Fill CONFIG, paste, run. It:
  1. unlinks the package (repairs below would otherwise be lost on a package update),
  2. rescales by the manifest's reference mesh (the FBX importer rescales bundles arbitrarily),
  3. puts the right SurfaceAppearance on every MeshPart from its "<piece>__<material>" name suffix,
  4. anchors everything and moves the model to its target pivot.
See README.md in this folder for the whole route.
]]
local CONFIG = {
	model = workspace.DF3_ImportTest.Crypt_Straight, -- the inserted model
	refName = "Straight_08__Ravencrest", -- manifest.ref (bundle_fbx.py writes <bundle>.json)
	refLongestStuds = 24, -- max(manifest.refSizeStuds)
	materials = { -- material suffix -> uploaded image ids
		Ravencrest = {
			ColorMap = "rbxassetid://83005520640780",
			NormalMap = "rbxassetid://74635744164924",
			RoughnessMap = "rbxassetid://130761599563710",
			material = Enum.Material.Slate,
		},
	},
	pivot = CFrame.new(-300, 600, 300),
}

local model = CONFIG.model
local link = model:FindFirstChildWhichIsA("PackageLink")
if link then
	link:Destroy()
end

local ref = model:FindFirstChild(CONFIG.refName, true)
assert(ref, "reference mesh not found: " .. CONFIG.refName)
local longest = math.max(ref.Size.X, ref.Size.Y, ref.Size.Z)
model:ScaleTo(model:GetScale() * CONFIG.refLongestStuds / longest)

local missing = {}
for _, p in model:GetDescendants() do
	if p:IsA("BasePart") then
		p.Anchored = true
	end
	if p:IsA("MeshPart") then
		local suffix = p.Name:match("__(.+)$")
		local spec = suffix and CONFIG.materials[suffix]
		if spec then
			for _, s in p:GetChildren() do
				if s:IsA("SurfaceAppearance") then
					s:Destroy()
				end
			end
			local sa = Instance.new("SurfaceAppearance")
			sa.Name = suffix
			sa.ColorMap = spec.ColorMap or ""
			sa.NormalMap = spec.NormalMap or ""
			sa.RoughnessMap = spec.RoughnessMap or ""
			sa.MetalnessMap = spec.MetalnessMap or ""
			sa.Parent = p
			p.Material = spec.material or Enum.Material.Plastic
		else
			table.insert(missing, p.Name)
		end
	end
end

model:PivotTo(CONFIG.pivot)
game:GetService("ChangeHistoryService"):SetWaypoint("DF3 apply_import " .. model.Name)
return { scale = model:GetScale(), unmatched = missing }
