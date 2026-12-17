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

## Drowned Ossuary enemies (2026-12-17)

Same package format, same `EnemyRigBuilder.luau`, same import steps as above. Built by `build_ossuary.py` (it uses
`build_enemies.py` as a library). The palette is cold and wet: grey-violet flesh, rotted linen, black-green weed,
chalky barnacles, rusted iron and green bronze. No warm glow anywhere. The Bellwarden's eye slit is the only
emissive, a faint cold violet.

| Body | Tris | Parts | Height x length | HipHeight | Root centre | Windup / strike | Walk |
|---|---|---|---|---|---|---|---|
| DrownedThrall | 19,870 | 15 (R15) | 6.52 tall | 2.3 | y 3.3 | windup 1.0 s, `strike` at 0.17 s (two-hand grab) | 1.1 s loop (slow, WalkSpeed ~6) |
| OssuaryCrawler | 19,178 | 20 (R15 + Jaw, Tail1..4) | 2.87 tall, 6.82 long (z -2.93..3.89) | 0.55 | y 1.55 | windup 0.5 s, `strike` at 0.13 s (lunge bite) | 0.43 s loop (fast skitter) |
| Bellwarden (boss) | 28,408 | 20 (R15 + Haft, Chain1, Chain2, Clapper, Eyes) | 10.34 tall | 3.7 | y 4.7 | windup 1.2 s, `strike` at 0.13 s (overhead flail slam) | 1.2 s loop |

- **DrownedThrall, pass 2**: a drowned corpse, a century under water.
  - Body: bloated but sagging, with sodden grey-green mottled skin, split seams and fine wrinkles. The hands and feet are paler and macerated.
  - Face: sunken and slack. The jaw has dropped, the eye sockets are empty and the hair hangs lank.
  - Covering: flat, torn burial wraps hang off the torso and limbs, river weed is draped over the shoulders, and
    barnacle and mussel clusters sit on the shoulders, back and forearms.
  - No glow anywhere. `ossuary_close.png` is the face and shoulder close-up.
- **Pivot**: the ground point, with the HumanoidRootPart centred above the feet. The crawler's limbs are named
  R15 (arms are the front legs, legs the hind legs). Its Jaw hangs off Head, and Tail1..4 chain off LowerTorso.
- **Bellwarden flail**:
  - `Haft` (the broken bell-clapper's shaft) is held in RightHand.
  - `Chain1`, then `Chain2`, then `Clapper` hang off it as a chain of Motor6Ds.
  - At the `strike` marker the clapper is on the floor in front of the boss (its low point is 0.05 stud). Spawn the slam
    shockwave there, at the Clapper part's position.
  - In idle and walk the chain hangs and swings with a lag.
  - Pass 2: the clapper is a heavy dark iron bell clapper, about 2.5 studs from the crown to the tip. It has a thick shank
    and a big pitted pear-shaped ball with a short flight under it. A torn fragment of the bell wall is still riveted to the crown
    on one side, with a small shard on the other. The chain links are thicker (0.11 radius, 0.072 bar).
- **Bellwarden Eyes**: `rig.glow = {"Eyes"}`, so `B.Build` makes it Neon (150, 105, 230), the same as the wraith.
  It is a thin slit inside the helm. If it reads too strong in the Ossuary, set `Eyes.Transparency = 0.3`.
- **Metal**:
  - glb_zero_metal ran on the thrall and crawler: their metal is 0.
  - The Bellwarden keeps its metal map (material `Bellwarden_Metal`). It is non-zero only on the iron plate,
    the bronze shards and the chain. The iron clapper (`b_clapper`) is 0.3 metal, rough 0.6-0.9, so it reads
    as pitted rust-black iron rather than polished metal. The Eyes material is plain.
- **Checks** (`<Name>_checks.json`):
  - Motor maths: largest error 0.0002 stud, across every keyframe of every animation.
  - Floor replay (Roblox Cubic InOut, 30 fps): the lowest point in every animation is at y ≥ 0.0005. This
    includes all three deaths: the thrall kneels and slumps on planted hands, the crawler splays flat, and the
    Bellwarden drops to its knees and slumps forward onto its hands.
  - verify_glbs: 0 bbox mismatches, every map is 1024.
- **Death**: as above, play `death` (1.6 s, 1.4 s, 1.8 s) before the joints break.
- **Renders**: `ossuary_rest|windup|attack.png` (and the thrall's `ossuary_close.png`), at eye level in the Drowned Ossuary's own lighting, with the
  official blocky R15 beside the creature.
  - The thrall and crawler stand in the first Straight, looking north up the corridor.
  - The Bellwarden stands on the Sanctum floor, with the fallen bell behind it.
  - `verify_<Name>_iso|plan.png` is the clean reload.

```
blender -b --factory-startup --python-exit-code 1 -P build_ossuary.py -- <Name> [preview|poses|anims [--write]|full]
blender -b --factory-startup -P ../dungeon/drowned/build_drowned.py -- scene        # -> build/drowned_scene.blend
blender -b ../dungeon/drowned/build/drowned_scene.blend -P render_ossuary.py -- <Name> <r15_blocky_official.json>
```

How the models are built:

- **Organic parts**: metaball families, one per part. Each is converted, then decimated to a per-part budget.
- **Normal detail**: baked from the undecimated, noise-detailed surface.
- **Cloth, armour, bow and teeth**: parametric surfaces and tubes.
