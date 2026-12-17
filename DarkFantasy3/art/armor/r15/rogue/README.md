# Rogue on the locked R15 body (run 887) - first pass, held

Built the same way as Ironbound and Wizard (`../kit/armour_set.py`, `../kit/garments.py`, `../kit/qkit.py`). Held until
Chandler OKs Ironbound in engine; not shown yet.

![preview](renders/rogue_preview.jpg)

```
blender -b --factory-startup --python-exit-code 1 -P build_rogue.py -- [fast] [export] [shots]
../kit/qa.sh Rogue RG                                          # last run: QA pass True, 0 errors
blender -b Rogue.blend -P ../kit/coverage.py -- Rogue <out>     # last run: worst 0.55 %
```

- **Pieces:**
  - a close hood: the lower face is a cloth mask, and only the eye band is a dark void;
  - a leather jerkin with a high collar, a baldric (`garments.strap`, lying on the jerkin's surface), a brass buckle and
    two front straps;
  - a belt, with a dagger sheathed across the small of the back (hilt to the right hand);
  - a hip skirt and two coat tails behind;
  - ONE boiled-leather pauldron, on the left shoulder only;
  - arm straps and bracers with brass bands;
  - leather flaps on the front and outside of each thigh;
  - tall boot shafts with two straps, and boots.
- **Hidden body:** `AvatarConfig.HideUnderArmour.Rogue` lists everything but the hands. The bare hands are under-suit
  dark oiled leather, which reads as gloves.
- **Export:** 13 GLBs (no hand pieces), 15,428 tris, plus `RG_*.png` and `parts.json`.
- **To improve before showing:**
  - the eye band reads faintly at full-body distance (make it deeper, or give it a bone or brass rim);
  - the jerkin is a straight tube (taper it to the waist and flare it over the hips);
  - the coat tails barely read from the back.
