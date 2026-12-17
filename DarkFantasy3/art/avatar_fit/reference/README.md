# Blocky R15: the one body every player has

Decision (Preston, 2026-12-16): every Dark Fantasy 3 player spawns on Roblox's default **blocky R15** body
(`AvatarService` + `AvatarConfig`). Rthro, Slender and custom bundles, and every height, width or proportion
slider, are replaced. Players keep their own skin colours, face, classic shirt and pants, and hats/hair.
**Build every armour, clothing and held item for this body and nothing else.**

`r15_blocky_official.json` is the measured body: every part's size, its centre above the floor, and every
attachment (the `*RigAttachment`s are the joint pivots). It comes from
`Players:CreateHumanoidModelFromDescriptionAsync(HumanoidDescription.new(), R15)`, which is exactly what players
spawn as. Axes: Roblox studs, X = the avatar's right, Y = up, -Z = facing.

| Part | Size (x, y, z) | Centre height |
|---|---|---|
| Head | 1.159 x 1.182 x 1.161 | 4.778 |
| UpperTorso | 1.943 x 1.698 x 1.004 | 3.392 |
| LowerTorso | 1.991 x 0.401 x 1.004 | 2.392 |
| Upper / lower arm | 1.001 x 1.242 / 1.118 x 1.002 | arms at x = +-1.5 |
| Hand | 0.984 x 0.316 x 1.028 | |
| Upper / lower leg | 0.993 x 1.363 / 1.301 x 0.973 | legs at x = +-0.5 |
| Foot | 1.009 x 0.312 x 1.001 | |
| HipHeight | 2.192 | |

Checked in Studio on 2026-12-16: a real player's avatar rebuilt the way `AvatarService.Blocky` does it matches
every number above to 0.001 stud.

**Trap:** these sizes come from the description's DEFAULT scales (BodyTypeScale 0.3, ProportionScale 1).
Setting BodyTypeScale 0 / ProportionScale 0 "to be plain" gives a different body (torso 2.0 x 1.6, hip 2.0).

## How to use it

- **Rigid pieces** (plates, helms, pauldrons, weapons): weld each piece to its body part (an Accessory on the
  part's attachment, or a Weld to the part), sized from the table. Every player has the same parts, so a piece
  that fits the reference fits everyone, with no cages.
- **Cloth that must bend** (robes, capes, gambesons): layered clothing still works. Fit it on the Classic
  mannequin (`ClassicMannequin_With-Cages.fbx`, already wired in `../fit_lib.py` / `../package.py`), not on
  Rthro or our 5.8-stud custom body.
- **In Blender:** build the reference as boxes from the json (one box per part at `pos`, `size`), parent your
  pieces to those boxes, and export in studs. The kit's `examples/seraph/build_seraph.py` does this.
- **NPCs:** `AvatarService.Blocky(userId)` returns the same blocky description for any user;
  `HumanoidDescription.new()` + colours is a plain blocky NPC.
