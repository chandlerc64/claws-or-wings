# The Sunken Crypt
Ravencrest underground, Dark Fantasy 3, place 81079930569057

[Kit sheet](renders/Kit.jpg) / [Long gallery](renders/corridor.png) / [The intercessor](renders/shrine.png) / [Sanctum](renders/chamber.png)

Start at the high end of the flight. The first breach admits cold light. The warm side chapel is a short detour at the junction. A second shaft marks the last gallery before the tall room. The suspended iron ring and raised tomb identify the far end of the fight space.

## Use with a generator

Read [kit.json](kit.json). It records **24 reusable parts** and **11 assemblies**. Load one FBX per part and instance the listed recipes, or use a complete assembly FBX for a static placement. Never spawn both versions. The brass 5.8-stud surveyor is only in the contact sheet. Some walls and roofs are hidden in assembly thumbnails to expose interiors.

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

Use the four 2048-square maps in maps/ on the Ravencrest material. Color is sRGB. Normal is OpenGL tangent space. Roughness and Metalness are linear. The atlas combines scanned diffuse and cavity AO, mineral tints, dark deposits, damp areas and streaks. AO is baked into Color at material scale. Contact shadows between separate pieces come from Cycles in these images and need runtime lighting. Wick is a separate emissive material. Use the light positions in kit.json as anchors, with brightness retuned for Studio. Do not copy Cycles watts directly. The moon shafts, world lighting and mist live in the Blender scene.

CC0 scan sources from Poly Haven: [Castle Wall Slates](https://polyhaven.com/a/castle_wall_slates), [Stone Floor](https://polyhaven.com/a/stone_floor) and [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry). Geometry is generated locally. See [Gothic field studies](../../../docs/references/gothic/README.md) and [density samples](../../../docs/references/gothic/DENSITY.md).

## Rebuild and QA

Run in this folder on Windows with Blender 5.3, Cycles OptiX, Python 3 via py, NumPy, Pillow and Georgia fonts. The committed maps allow an offline Blender build. Only the optional first two commands need the texture cache or network.

~~~powershell
node fetch.mjs
py bake.py
blender -b --factory-startup --python-exit-code 1 -P build_crypt.py
py layout.py
blender -b --factory-startup --python-exit-code 1 -P verify_fbx.py
py proofs.py
~~~

The build saves SunkenCrypt.blend with packed maps and the sample assembled, exports FBX files, renders the three 5.25-stud eye views and composes the sheet. Optional arguments after -- are export, final, preview or sheet. For an isolated sheet run, follow with py proofs.py panel.

[verified.json](verified.json) is a fresh FBX import report. Each mesh stays under 10,000 triangles. A complete room contains multiple meshes and can exceed that count in aggregate. Preserve the splits on import. The checks cover dimensions, origins, UVs, material slots, triangle totals and socket alignment. They do not simulate party movement, Roblox streaming, collision or runtime performance.

