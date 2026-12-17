# Sunken Crypt enemies (plan item 4, bodies half)

These are the three bodies EnemyService looks for, by name, in `ServerStorage.DF3_EnemyBodies`: **CryptGhoul**,
**BoneArcher** and **CryptWraith**. Each one is a set of rigid parts on Motor6Ds, using R15 part and joint names.
When the AI breaks the joints on death, the parts tumble.

| Body | Tris | Parts | Height | HipHeight | Root centre | Windup / strike |
|---|---|---|---|---|---|---|
| CryptGhoul | 19,412 | 15 (R15) | 5.70 hunched (6.6 upright) | 2.2 | y 3.2 | windup 0.8 s, `strike` at 0.14 s |
| BoneArcher | 18,800 | 19 (R15 + Bow, StringTop, StringBottom, Arrow) | 6.00 | 2.2 | y 3.2 | draw 0.9 s, `release` at 0.05 s |
| CryptWraith | 13,788 | 20 (no legs, + Tatter1..10, Eyes) | 6.86, hem 0.97 off the floor | 3.2 | y 4.2 | windup 0.45 s, `strike` at 0.12 s |

## Per-creature files (`<Name>/`)

- **`<Name>.glb`**: one MeshPart per part, in the rest pose, with Roblox axes (Y up, faces -Z), origin = the ground
  point.
  - One material, with baked 1024 maps: colour (AO multiplied in), roughness and normal.
  - glb_zero_metal has run. The ghoul and wraith metal maps are all 0. The archer keeps its baked metal map
    (material `BoneArcher_Metal`), and it is non-zero only on the iron: helm, pauldron, breastplate scrap, tassets,
    greave and arrowheads.
  - The wraith's `Eyes` part has a plain glow material (`CryptWraith_Glow`, no maps).
- **`<Name>Data.luau`**: the rig plus all 6 animations, as a ModuleScript table. It is generated, so don't edit it.
  The same data is in `<Name>_rig.json` and `<Name>_anims.json`.
- **`<Name>_studio.json`**: the bbox, used by verify_glbs.
- **`<Name>.blend`**: the rig and the actions. The maps sit beside it as relative PNGs.
- **`<Name>_color|rough|normal|metal.png`**: the baked maps.
- **Renders**:
  - `crypt_rest.png`, `crypt_windup.png` and `crypt_attack.png`: eye level, in SunkenCrypt.blend's own lighting,
    with the official blocky R15 beside the creature for scale;
  - `verify_<Name>_iso.png`: the clean-Blender reload.

## Into Studio (Atlas)

1. Import `<Name>.glb` (3D Importer).
2. Put `studio/EnemyRigBuilder.luau` and `<Name>Data.luau` in as ModuleScripts. Then run:
   `B.Build(model, data)`, which re-places the parts, makes the HumanoidRootPart and the Motor6Ds, and sets the
   wraith's Eyes to Neon violet.
3. Name the model after its type and put it in `ServerStorage.DF3_EnemyBodies`. EnemyService adds the Humanoid
   and sets HipHeight.
4. Run `B.MakeSequences(data)`. It returns one KeyframeSequence per animation: `idle`, `walk` (the float, for the
   wraith), `windup`, `attack`, `hit` and `death`.
   - Every keyframe uses Cubic InOut.
   - Priorities: Idle, Movement, then Action.
   - Save each sequence to Roblox (Animation Editor) to get its id. For a quick test in Studio only, use
     `AnimationClipProvider:RegisterAnimationClip`.

## Wiring notes for EnemyService

- Rig maths: `Part1 = Part0 * C0 * Transform * C1:Inverse()`. C0 and C1 are pure offsets, and every rest
  rotation is the identity. `build_enemies.py` rebuilds every part from the JSON at every keyframe of every
  animation and compares the result with Blender: the largest error is 0.0003 stud.
- **Markers** (KeyframeMarker):
  - ghoul and wraith attack: `strike`. Apply the damage here.
  - archer windup: `nock` at 0. Show the Arrow part.
  - archer attack: `release` at 0.05. Hide the Arrow part and fire the projectile from it. Then `reload` at 0.7.
  - I suggest the Arrow part start hidden (Transparency 1) and appear only from `nock` to `release`. At rest it
    hangs down by the leg.
- **Windup matches EnemyConfig**: 0.8 s, 0.9 s and 0.45 s. Each attack animation starts from its windup's last pose.
- **Walk cycles match WalkSpeed**: 0.7 s for the ghoul (10), 0.6 s for the archer (12). The wraith's float loops
  every 1.6 s.
- **Death**: EnemyService currently destroys every Motor6D at once, so the `death` animation (1.4 to 1.6 s) only
  shows if it plays first. Delay the break by the death length, or break the joints after `death` ends. The death
  pose keeps the root offset (a collapse toward the floor).
- **Archer string**: StringTop and StringBottom pivot at the bow tips. Each half is the full-draw length, so at rest
  the two overlap into one straight string, and during the draw they rotate so their ends follow the hooked fingers.
  The draw pose is solved with IK, so the nock lands on the bow plane to within 0.01 stud.

## Rebuild

```
blender -b --factory-startup --python-exit-code 1 -P build_enemies.py -- <Name> [preview|full]
blender -b <SunkenCrypt.blend> -P render_crypt.py -- <Name> <r15_blocky_official.json>
blender -b --factory-startup --python-exit-code 1 -P build_enemies.py -- <Name> anims [--write]
```

**`anims` mode** refreshes only the animations; the GLB, maps and rig stay untouched.
- It rebuilds the rig and asserts it matches the committed `<Name>_rig.json` within 0.001.
- It re-runs the motor-maths check.
- It runs `floor_check`, which replays the anim JSON the way Roblox plays it: lerp/slerp with Cubic InOut between
  keyframes, sampled at 30 fps. It prints the lowest vertex per animation.
- `--write` rewrites `<Name>_anims.json` and `<Name>Data.luau`. The `rig` section stays byte-identical.

**Death floor fix (2026-12-17).** Lowest point at any frame of `death`:
- **CryptGhoul:** -0.031, the standing soles at t=0, the same as idle. It was -1.19 (hands). The elbows now fold so
  the forearms land flat and the palms plant.
- **CryptWraith:** +0.023. It was -1.76 (tatters and claws). The robe settles on the floor (root drop -1.98 instead
  of -3.05), each tatter swings out or under to lie flat, and the claws plant.
- **BoneArcher:** -0.054, the soles at t=0.3, level with idle (-0.049) and walk (-0.052). It was -0.26 (a foot
  at t=0.43, mid-fall). A new key at 0.45 bends the knees before the body drops, and the root drop is eased
  (-1.04 at 0.7, -1.98 at the end, was -1.3 / -2.15).

How the models are built:

- **Organic parts**: metaball families, one per part. Each is converted, then decimated to a per-part budget.
- **Normal detail**: baked from the undecimated, noise-detailed surface.
- **Cloth, armour, bow and teeth**: parametric surfaces and tubes.
