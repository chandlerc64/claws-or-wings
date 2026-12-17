# VFXKit

Effects as data. One shared module builds ParticleEmitters / Beams from compact specs, so an effect lives
in a config table and can be applied in game, from a server builder, or by an edit-time applier script.
Knowledge base behind the numbers: the roblox-craft skill's `references/vfx.md` (distilled from the kit
author's VFX Lab study).

## API (`Shared/Modules/VFXKit`)

```lua
VFXKit.Emitter(parent, spec) -> ParticleEmitter
VFXKit.Beam(a0, a1, spec) -> Beam
VFXKit.Attachment(parent, offsetOrCFrame, name?)
VFXKit.Ring(part, cframe, radius, beamSpec) -> beam, beam   -- flat circle: 2 half-circle beams, CurveSize 4/3 r
VFXKit.Recipe(parent, "Sparkles", { Color = ... }) -> { emitters }  -- every layer of VFXConfig.Recipes[name]
VFXKit.Fire(root, slow?)       -- Emit every burst emitter (EmitCount after EmitDelay); slow = review TimeScale
VFXKit.SetTimeScale(root, ts)  -- freeze-frame review: emit, wait, SetTimeScale(root, 0), capture, thaw
VFXKit.InstantOn(root)         -- Enabled + TimeScale 25 for Lifetime/25 (no "swell in")
VFXKit.InstantOff(root)        -- Enabled = false + Clear() (no hang)
VFXKit.NSeq / CSeq / Fade      -- sequence helpers
```

Emitter spec keys: `Name, Tex, Rate, Life, Size, Fade, Color, LE, LI, Bright, Speed, Spread, Rot, Spin,
Drag, Accel, Orient, Dir, Squash, Z, Locked, Inherit, TimeScale, Enabled, Shape {shape, style, inOut,
partial}, Flip/FlipMode/FlipRate/FlipRandom, Emit {count, delay}`. Defaults: LE 1, LI 0, Bright 1,
Rotation -360..360, Speed 0.001.

## Config (`VFXConfig`)

- `Tex`: texture catalog by name (workhorses, flipbooks, black-background ones, the kit author's uploads).
- `Flipbooks`: texture -> layout, applied automatically. `Fades`: dip / out / late / impact / soft.
- `InstantOnTimeScale` 25. `Recipes`: Glow, Glint, Sparkles, Motes, Bubbles, ImpactSparks, Embers, Steam,
  FloorRing, Reveal, Impact (8-layer golden burst), Campfire, LimbStatus (per-body-part status aura), Contrast.
  Add the game's own recipes here.

Worked multi-part examples (beams, procedural lightning, spinning infall) and the lab tools to build, review and
study effects live in `<kit>/vfx/` (`vfx/README.md`).

## Studio-side expectations

None. Hand-made VFX templates (a game's own) can sit beside these; `WorldFX`'s `Juice.PlayAuthored` fires
templates authored with `EmitCount / EmitDelay / EmitDuration` attributes.

## Traps

- **LightInfluence**: `Instance.new` default is 0, Studio-inserted is 1. The kit sets 0 (unlit).
- **Black-background textures MUST run at LE 1** or the black square shows (listed in VFXConfig).
- Bright/pale scenes: pure additive glows and beams vanish; use LE 0.4-0.6 colour layers + the Contrast recipe.
- Glow cores at Brightness > 1 on other additive layers blow out to a white blob - keep cores saturated, Bright <= 1.
- A big dark (LE 0) particle in front blots out everything behind it: keep void layers small and behind (Z < 0).
- Glass hides particles inside it - containers = transparent SmoothPlastic 0.65-0.7, inside emitters ZOffset ~ radius.
- Author at the model's native size, apply, THEN `ScaleTo` (it scales Size/Speed/Accel, beam widths, not ZOffset).
- Size/Transparency envelopes must satisfy `env <= min(v, 1-v)` or Roblox rejects the keypoint.
- Banned: the stock `sparkles_main.dds`.
- Edit-mode particles only simulate near the editor camera: park it (CFrame + Focus) before capturing.
