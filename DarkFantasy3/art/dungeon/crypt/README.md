# The Sunken Crypt
Ravencrest underground, Dark Fantasy 3, place 81079930569057

[Pass 2 vs pass 3](renders/Comparison.jpg) / [Kit comparison](renders/KitComparison.jpg) / [Kit sheet](renders/Kit.jpg) / [The intercessor](renders/shrine.png) / [Saint close-up](renders/saint.png) / [Sanctum](renders/chamber.png) / [Long gallery](renders/corridor.png) / [Moonwell](renders/breach.png)

Start at the high end of the flight. The first breach admits cold light. The warm side chapel is a short detour at the junction. A second shaft marks the last gallery before the tall room. The suspended iron ring and raised tomb identify the far end of the fight space.

## Use with a generator

Read [kit.json](kit.json). It records **24 reusable parts** and **11 assemblies**. Load every FBX listed in kit.json under files[name], preserving the file origin. Each key is a filename and its value is the verified triangle count. The unnumbered file is the first partition. Suffixes _02, _03 and up are additional pieces of that same model. They all share a datum. Do not stack, offset, recenter or weld partitions.

For the generator, cache the 24 part sets and instance the child transforms in recipes. For a static preview, load the files for the selected assembly directly. Never spawn both versions. The brass 5.8-stud surveyor is only in the contact sheet. Some walls and roofs are hidden in assembly thumbnails to expose interiors.

- One Blender unit equals one stud. Authoring axes are east +X, north +Y, up +Z. The FBX uses Y up and -Z forward. Map Blender (x,y,z) to Roblox (x,z,-y). Confirm a Flagstone is 16 by 16 at import. Disable automatic recentering and scaling. Keep the origin at the southwest floor corner, including on ceilings. For assemblies keep the file origin and the child transforms. Bounds include ornament, mortar and buried foundations.
- Each entry is [name, [x,y,z,q]]. Place with translation times a positive quarter turn q about Blender Z. In Roblox use CFrame.new(x,z,-y) * CFrame.Angles(0,q*math.pi/2,0). Compose parent times child. The offsets in the manifest already incorporate rotation. For new placements pass the desired **minimum cell coordinates** to layout.snap, which compensates for rotation about the pivot.
- A single cell runs from (0,0) to (16,16). Ports are edge midpoints at floor level. Match opposite directions at identical XYZ. Reserve a central 12-stud lane. Decorative roots, rubble, chain and wax should have collision disabled. Provide simplified invisible floor, ramp, jamb and wall colliders when integrating. Keep complete level envelopes separated vertically. The 12-stud descent changes elevation and does not provide clearance to stack a second 24-stud passage directly overhead.
- For a south edge place the wall at (0,0,0,0). East uses (16,0,0,1), north (16,16,0,2), west (0,16,0,3). Stone faces inward. A single shared boundary needs one structural owner. Use opposing facing walls for back-to-back closed cells only where both faces must be seen. Keep small overlaps in the decorative trim out of collision.
- Build one closure per socket. Lancet is open. Gate adds the iron-strapped leaves. Portcullis adds the grille. Use Doors or Grille alone when animating a closure. They are static meshes in this pack. For moving double doors split the leaf islands at X=8 and hinge at the jambs.
- Floors are Flagstone, Broken and Drain. Choose one per cell. Wall, Ossuary, Loculus and Ruin are south-edge variants. Inner and Outer are small return pieces for exposed corners. Pillar is centered on (8,8). Vault and Breach start at the same floor datum as the floor. Breach includes base rubble. Do not add a second intact roof above it.
- HighPier, HighVault, Crown, Clerestory and Censer belong to the Sanctum. The 40-stud height is measured to the underside of the vault crown. Allow 42 studs including rib and shell overhang. Dais, Saint and Cresset can be placed independently.

| Assembly | Ports before rotation | Placement |
|---|---|---|
| Straight, Moonwell | S N | One cell, intact or collapsed ceiling |
| Turn | E N | One cell, outside walls south and west |
| Tee | S E W | One cell, north wall |
| Cross | S E N W | One cell with a drain |
| Shrine, Tomb | S | One-cell terminal rooms |
| Gate, Portcullis | South boundary | Add to a floor at a free edge |
| Descent | S high, N low | Entry Z=0, exit Z=-12. Flight alone has the same orientation |
| Sanctum | S at X=24 | Reserve 3 by 3 cells. Clear floor around four piers, four fire bowls and a raised sarcophagus |

[layout.py](layout.py) generates nine placements. The chamber accounts for nine cells within the 17-cell footprint. Eight port pairs join. The sole open port is the stair entrance. Replace proof() to experiment with another route and update the expected open ends in check().

## Materials and lighting

Use the four 2048-square maps in maps/ on the Ravencrest material. Color is sRGB. Normal is OpenGL tangent space. Roughness and Metalness are linear. The atlas combines scanned diffuse and cavity AO, mineral tints, dark deposits, damp areas and streaks. AO is baked into Color at material scale. Contact shadows between separate pieces come from Cycles in these images and need runtime lighting. Flame, Taper, Smoke and Grime use 1024-square transparent textures named after the material (Grime is not emissive: dark streak cards on the walls). Use the alpha channel as transparency, enable double-sided rendering, and keep cards out of collision. Coal is the ember material (atlas code 19; atlas cell 11 is now the Saint limestone). The Blender emission and smoke shaders need matching effects when integrating into Studio. Use the light positions in kit.json as anchors, with brightness retuned for Studio. Do not copy Cycles watts directly. The moon shafts, world lighting and mist live in the Blender scene.

CC0 scan sources from Poly Haven: [Castle Wall Slates](https://polyhaven.com/a/castle_wall_slates), [Stone Floor](https://polyhaven.com/a/stone_floor) and [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry). Geometry is generated locally. See [Gothic field studies](../../../docs/references/gothic/README.md) and [density samples](../../../docs/references/gothic/DENSITY.md).

## Rebuild and QA

Run in this folder on Windows with Blender 5.3, Cycles OptiX, Python 3 via py, NumPy, Pillow and Georgia fonts. The committed maps allow an offline Blender build. The first three commands are optional when using the committed maps. Run them in order to refresh the full texture set.

~~~powershell
node fetch.mjs
py bake.py
py weather.py
blender -b --factory-startup --python-exit-code 1 -P build_crypt.py
py layout.py
blender -b --factory-startup --python-exit-code 1 -P verify_fbx.py
py proofs.py
~~~

The build saves SunkenCrypt.blend with packed maps and the sample assembled, exports FBX files, renders the four 5.25-stud eye views and composes the sheet. Optional arguments after -- are export, final, preview or sheet. For an isolated sheet run, follow with py proofs.py panel.

[verified.json](verified.json) is a fresh FBX import report. Every file stays under 10,000 triangles across all its meshes. The file counts are also checked against the total for each recipe. A complete room contains multiple meshes and can exceed that count in aggregate. Preserve the splits on import. The checks cover dimensions, origins, UVs, material slots, triangle totals and socket alignment. They do not simulate party movement, Roblox streaming, collision or runtime performance.



## Pass 2 review

The four camera pairs use the same transforms in each pass. The first three originals come from 804b3fe. The fourth was generated by running the original geometry and lighting with the new breach camera. The before/ folder holds those plates and the original sheet for proofs.py.

| Check | Where to look |
|---|---|
| Wetness | Chamber foreground and the three floor plates. A shallow inset carries a smooth reflective center, feathered mineral rim and intact flagstone texture. |
| Fire | Cresset close-up and the aisle lamps. Crossed alpha planes carry the heat gradient. Coals and wisps sit above the rim. |
| Stone profiles | Inner, Outer, Pillar and HighPier. Six clustered shafts have their own foot, collars and bell mouldings. |
| Carving | Shrine. Look for denser robe folds, recessed eye sockets, jawbones and recessed slate tablets. |
| Age | Gallery. Joint stains, moss, webs, woody tendrils and bone fragments remain outside the traffic lane. |
| Vertical scale | Breach camera shows the skylight and rubble in one frame. Flight and Descent are viewed from the low landing. The assembly thumbnail hides the near side wall. |
| Crown | A band of small blind arches, bosses and stepped mouldings fills the wall-to-vault transition. |
| Value separation | Chamber ring candles warm the underside of the high vault. The floor remains cooler. proofs.py reports the share of pixels below 96/255 luma and checks for zero black pixels. |

FBX validation covers geometry, UV presence and budgets. Lighting, card blending and character collisions still need a Studio pass. The art bible was unavailable in the local checkout, so these are checks against the eight review notes.

## Pass 3 review

Taken over from Codex (usage limit) on `forge/crypt-pass3`. Plates: [pass 2 vs pass 3](renders/Comparison.jpg), same cameras both sides (the Saint close-up camera is new, so its pass-2 plate was rendered from the pass-2 code with that camera). Pass-2 renders are kept in pass2/.

| Fix | What changed | Where |
|---|---|---|
| Saint | Rebuilt in [saint.py](saint.py) as smooth quad grids: a robe whose folds hang from the waist and pool over the plinth, a cord belt, a scalloped mantle with a closed underside, bell sleeves, praying hands, a deep pointed cowl with a turned rim and a face set back in it. Noise chips bite the hem, cuffs, mantle edge and hood rim. Halo removed. Weathered limestone in atlas cell 11: each vertex carries a cavity value (fold valleys, recesses, under the mantle, the cowl interior, rain-like runs) written into V, so the grime and AO follow the carving. 20,912 tris in 3 FBX. | shrine, saint |
| Puddles | Basins replaced by two larger pools per floor tile. Stones inside the pool sink under a 0.02 water sheet, the ring around them tips its near edge under, so the outline follows the joints. Cell 9 is mapped radially per pool: glossy water film at the centre, a damp darkened margin that fades out. The Sanctum pools sit in front of the south-west cresset and under the moon shaft. | chamber, corridor, shrine, tiles 01-03, 28 |
| Moss | Bright green removed. Dark desaturated teal-green only in the scan's cavities, weighted to the lower courses; cell 3 is now damp stone with moss in its pits; wall tufts moved to the lowest courses. | kit sheet |
| Chamber colour | Practicals less red, censer ring 1180 -> 430 W and centre 5900 -> 1300 W, banners umber not mauve. The vault reads cold blue-grey; warm light only at the censer, cressets and dais. | chamber |
| Density | Grime-streak cards under string courses, course joints and niche sills; extra rubble, bones and a skull tucked at every wall base; bones on the loculus sill; three more root clusters per vault, four round the breach, four in the high vault; two corner webs in the high vault. The central lane stays clear. | corridor, breach, chamber |

Section 8 numbers ([check_frame.py](check_frame.py), copied from art/town):

| Shot | Shadow | Black | Violet | Warm | Cool shadows |
|---|---|---|---|---|---|
| shrine | 91.8% | 0.12% | 0.07% | 1.42% | yes |
| saint | 91.2% | 0.57% | 0% | 0.17% | yes |
| chamber | 68.9% (pass 2: 54.3%) | 0% | 0.03% | 0.69% | yes (pass 2: no) |
| corridor | 87.3% | 0.33% | 0% | 0.46% | yes |
| breach | 89.5% | 0.11% | 0% | 0.14% | yes |

Rebuild as above (bake.py and weather.py are deterministic; run them before build_crypt.py). `-- preview only=shrine,saint` renders chosen views quickly; `-- saintdbg` renders a four-view Saint turnaround to proof/. SunkenCrypt.blend is saved uncompressed, scrubbed of local paths, then zstd-compressed.

Still open: Studio import of the new Saint, Grime and water (Atlas's route), and a faint seam at the hood peak in the close-up.
