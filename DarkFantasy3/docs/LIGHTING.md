# Dark Fantasy 3: world lighting (blood moon)

Chandler, 2026-12-17: three references for the world's lighting, then "blood red" for the moon.
The three pictures: a mushroom-capped cliff hamlet under a dense violet starfield; a black gothic castle under a
blood moon in a crimson sky with purple valley mist; teal-lit ruins under a violet sky with one red lantern.

## What the place does now

- **One source of truth:** `src/ReplicatedStorage/Shared/Config/LightingConfig.luau`, applied by
  `src/ServerScriptService/Game/Services/LightingService.luau` on server start (it creates any missing
  Atmosphere / Bloom / ColorCorrection / Sky). The Edit-mode Lighting has the same values, so Studio shows it too.
- **The moon is the key light.** `ClockTime 10` + `GeographicLatitude -24` aim the "sun" at
  (0.338, 0.585, -0.737): 36 degrees up, just left of Ravencrest seen from the village. The red moon is baked
  into the skybox on exactly that direction, so the castle stands as a black silhouette against it and the
  light on the world comes from where the moon is. `CelestialBodiesShown = false` (no sun disc).
- **Sky:** `art/map/sky_blood.py` (numpy in headless Blender, about 15 s):
  `blender -b --factory-startup --python-exit-code 1 -P sky_blood.py -- <abs out dir> 1024 preview`.
  Plum sky going dark at the zenith, violet horizon, torn cloud banks lit crimson only near the moon, sparse
  stars up high, the NASA LRO moon map tinted blood red, 7 degrees across. Ids are in LightingConfig.
  Use an ABSOLUTE out dir: Blender saved relative paths somewhere else.
- **Palette in the world:** rose-crimson key (`ColorShift_Top 200,80,120`, Brightness 0.9), violet outdoor
  ambient (84,52,150) so shadow sides stay readable, violet haze (Atmosphere Decay) with only a little plum toward
  the moon.

## What went wrong on the way (keep these)

- Pure red key light + red Atmosphere.Color + Glare turned the whole frame red, sky included. Red belongs to the
  moon, its clouds and the sky right around it; the world stays violet (that's how ref 2 reads).
- Atmosphere Density 0.36 hazed Ravencrest into a pale red ghost; 0.26 keeps it a black silhouette.
- ColorCorrection Contrast 0.16 crushed the plum sky and the violet mountains to black; 0.04 keeps them.
- Roblox renders the skybox darker and redder than the numpy preview: judge the sky in Studio, not the preview.

## Not done / open

- Ref 3's teal sheen on stone isn't in: it fights the red moon. If wanted, add a few big faint teal lights on
  key stone areas (square, bridge, crypt gate), not a global change.
- The hero ground chunks round the tavern and one north peak render flat lavender-white (their ColorMaps are
  set but don't show), and the tavern interior renders near-white. These are asset/texture problems; the
  violet light makes them louder. See NOTES.md session 10.
- Forge's `check_frame.py` still rejects violet over 5%; the Blender render lighting should be moved to this
  target too.

Before/after: the previous Lighting children and values are parked in `ServerStorage.DF3_Lighting_PreBlood`.
Sky preview: `art/map/renders/lighting/sky_blood_preview.png`.
