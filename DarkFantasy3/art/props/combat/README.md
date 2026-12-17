# DF3 combat props (plan item 14)

A training dummy and the three class weapons, built in Blender at the semi-realistic / Voidcrystal bar
(ART_DIRECTION.md: worn iron, oiled wood, sackcloth, no Halloween). Each folder is one package:
`<Name>.glb` (baked 1024 PBR, `glb_zero_metal` run, real metal only on the metal), the maps,
`<Name>_studio.json` (bbox, tris, grip, weld), `<Name>.blend`, and `preview_*` from `verify_glbs`.

| Package | Tris | Size (studs) | Notes |
|---|---|---|---|
| `IronboundLongsword/` | 8,680 | 4.5 long, 1.6 guard | 3 shallow nicks, langets, faceted pommel |
| `WizardStaff/` | 3,400 | 6.0 long | twisted iron tines round a dull violet crystal; glow mask on the crystal only |
| `RogueDagger/` | 3,184 | 1.8 long | one mesh; clone it for the left hand |
| `TrainingDummy/` | 8,004 | 5.8 tall, 3.4 wide | Base 1,236 / Torso 5,252 / Head 1,516, rigged |

Build: `blender -b --factory-startup -P build_combat.py -- <Name> full` (`look` = quick stills only).
Scale renders: `blender -b --factory-startup -P render_village.py -- <Name|all> [samples]` -> `renders/`.

## Weapons: grip points and welds

Every weapon GLB has an empty named **`Grip`** at the origin = the centre of the fist, with **+Y up the
blade/shaft**, X across the blade, Z through the flat. As a MeshPart, Roblox centres the part on its bbox, so
the grip sits at `offset_from_meshpart_centre`:

| Weapon | Grip offset from MeshPart centre (C1) | bbox min .. max (mesh-local) |
|---|---|---|
| IronboundLongsword | `(0, -1.48, 0)` | (-0.8, -0.77, -0.157) .. (0.8, 3.73, 0.157) |
| WizardStaff | `(0.003, -0.614, 0)` | (-0.305, -2.4, -0.305) .. (0.299, 3.628, 0.305) |
| RogueDagger | `(0, -0.35, 0)` | (-0.3, -0.55, -0.097) .. (0.3, 1.25, 0.097) |

Weld to the blocky R15 hand (the hand's GripAttachment is at (0, -0.158, 0); the fist centre is a touch above
it):

```lua
local w = Instance.new("Weld")
w.Part0 = character.RightHand          -- LeftHand for the second dagger
w.Part1 = weapon                        -- the MeshPart
w.C0 = CFrame.new(0, -0.06, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
w.C1 = CFrame.new(gripOffset)          -- from the table above / <Name>_studio.json weld.C1
w.Parent = weapon
```

The blade leaves the fist on the thumb side (hand -Z): it points forward with the arm down, and up with the
arm raised forward (see the renders). If the importer half-turns meshes (as it did with the enemies), use
`C1 * CFrame.Angles(0, math.pi, 0)`.

**Daggers:** one `RogueDagger` MeshPart, cloned; weld the clone to `LeftHand` with the same C0/C1.

**Staff glow:** `SurfaceAppearance.EmissiveMaskContent` = `WizardStaff_emissive.png` (white only on the
crystal), `EmissiveTint` = (133, 48, 235), `EmissiveStrength` ~1. Nothing else on any prop glows.

## Training dummy

- Origin = the ground point under the base centre (the HumanoidRootPart pivot); the dummy faces -Z.
- Three rigid MeshParts: `Base` (planks, post), `Torso` (sack body, arms, shield, rope; pivot `Waist` at
  y 2.75), `Head` (sack head and dented kettle helm; pivot `Neck` at y 4.72), so it can flinch on a hit.
- Rig the same way as the crypt enemies: `EnemyRigBuilder` (`DarkFantasy3/art/enemies/studio/`) with
  `B.Build(model, TrainingDummyData)` builds the HumanoidRootPart (2, 2, 1) and the Motor6Ds. Anims in
  `TrainingDummy_anims.json` / `TrainingDummyData.luau`: `idle` (3.2 s loop, a faint sway) and `hit`
  (0.8 s, marker `impact`). The motor maths checks within 7e-05, and the lowest point over both anims is
  y -0.011.
- Keep the tags `TrainingDummy` + `Enemy` and the Humanoid on the model (Atlas).

## Checks run

- `verify_glbs` on all four: clean reload, bbox err 0.000, all maps 1024, no plain materials.
- Every weapon GLB has the `Grip` node at the origin, and the staff GLB carries the emissive texture.
- Renders in `renders/`: `<Name>_scale.png` (eye level in the village night lighting, next to the blocky R15)
  and `<Name>_fp.png` (first person, 70° vertical FOV), plus `TrainingDummy_scale.png` / `_close.png`.
