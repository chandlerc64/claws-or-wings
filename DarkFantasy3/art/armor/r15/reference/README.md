# Locked R15 body: the armour base (run 887)

Every DF3 character (player, respawn, shopkeeper) is this one body: `AvatarConfig.Body` / `Scales`.
Roblox's free **Man** R15 body (catalog bundle 238) with its dynamic head, at BodyType 1, Proportion 0, and
Height/Width/Depth/Head 0.95. Hip height 2.75, about 6.3 studs tall.

| File | What |
|---|---|
| `r15_model.json` | every part: Size, MeshSize, MeshId, CFrame relative to HumanoidRootPart (rest pose); all 15 joints (AnimationConstraint: Part0/Part1, C0 = Attachment0.CFrame, C1 = Attachment1.CFrame); all 49 attachments; the scales |
| `parts/<Part>.obj` | each body part's mesh at TRUE size, in the part's own space (centred on the part origin) |
| `parts/Head_box.obj` | the head as its exact bounding box. The dynamic head mesh can't be read ("no permission to load asset"), so helms use this box plus HatAttachment / HairAttachment / FaceFrontAttachment from the JSON |
| `r15_body_rest.obj` | all parts assembled in HumanoidRootPart space, rest pose, one object per part |
| `r15_body_rest_preview.png` | front and side wireframe of the above, 1 grid line = 1 stud |

Units are studs on Roblox axes: +Y up, -Z forward (the character faces -Z). To import into Blender, use the OBJ
importer with Forward = -Z and Up = Y at scale 1, so 1 Blender unit = 1 stud.

**Armour fitting** works the way `AvatarService.Dress` welds it:
- Model each piece around its body part in that part's space (`parts/<Part>.obj`).
- Export it, then put it in `ServerStorage.ClassArmour/<Class>/` as a MeshPart.
- Give it the attributes `Part = "<Part>"` and `Offset = <CFrame in the part's space>`.
- It is welded rigidly, so it follows the joint exactly.

**Rebuild:** `tools/studio_import/export_r15_reference.luau` (instructions in its header). Re-run it after changing
`AvatarConfig.Body` or `Scales`.
