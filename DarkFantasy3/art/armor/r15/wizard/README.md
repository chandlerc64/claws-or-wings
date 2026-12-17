# Wizard on the locked R15 body (run 887)

Built the same way as Ironbound (`../ironbound/README.md`): the shared pipeline `../kit/armour_set.py`, cloth shapes in
`../kit/garments.py`, the plate kit `../kit/qkit.py`. Held until Chandler OKs Ironbound in engine.

![preview](renders/wizard_preview.jpg)

## Build

```
blender -b --factory-startup --python-exit-code 1 -P build_wizard.py -- [fast] [export] [shots]
../kit/qa.sh Wizard WZ                                         # last run: QA pass True, 0 errors
blender -b Wizard.blend -P ../kit/coverage.py -- Wizard <out>   # last run: worst 0.29 % (junction margins)
```

- **Look:** near-black violet wool (desaturated so the violet night doesn't turn it lilac; painted to median luminance
  0.085, not the plate sets' 0.13), bone-white stole and sleeve bands, dark leather sash, pouch, boots and hand wraps,
  an aged-brass amulet and clasp.
- **Pieces:** a deep hood with a dark face void and a peak leaning back (`garments.hood`); a mantle with five ragged
  points; the robe body with a bone stole and amulet; a sash with clasp and a pouch on the back hip; a hip skirt;
  pointed tabards front and back; upper sleeves; bell sleeves hanging long behind the forearm, dark-lined, with a bone
  band; leather hand wraps; a split robe skirt of four panels per thigh and four ragged panels per shin, open on the
  inside so the legs never touch each other's cloth; leather boots with a turned cuff.
- **Rigid robe:** every piece rides ONE body part, so the skirt parts when the legs swing (a slit robe). The tabards hang
  off the hips with flare, so a thigh swinging 45 degrees stays under them.
- **Hidden body:** `AvatarConfig.HideUnderArmour.Wizard` hides the head, torso, arms, legs and feet; the set's under-layer
  (dark trousers / sleeves) and boots replace them. The hands stay bare (under-suit colour) out of the sleeves.

## Export (`export/`)

`Wizard_<Part>.glb`: 15 files, one MeshPart per body part, 16,472 tris; `WZ_*.png` atlases; `parts.json` (same contract as
Ironbound). Into the game exactly as Ironbound, into `ServerStorage.ClassArmour.Wizard`.
