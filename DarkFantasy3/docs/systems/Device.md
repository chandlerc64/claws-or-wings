# Device

One client module that answers "what is this running on". Harvested from +1 Log Rolling (2026-10-19 mobile scan:
pixel-sized pops, markers and speed lines took a third of a phone screen, so each one got a `Touch` multiplier).

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Modules/Device.luau` | `TouchOnly()`, `Kind()` |

- `Device.TouchOnly()`: touch screen and no keyboard (phones, tablets). A laptop with a touch screen counts as PC.
- `Device.Kind()`: `"PC"`, `"Mobile"` or `"Console"` (ten-foot interface), for analytics and per-device sizes.

## Knobs

None. A system that sizes things in pixels keeps its own `Touch` multiplier in its config and applies it when
`TouchOnly()` is true (GainFly, GuidePointer, Attention and SpeedLines do this; so do UiPack's Celebrate, Tutorial's
Spotlight and Milestone's card). UiPack depends on Device, so every scaffolded game has it. Never inline the
`TouchEnabled and not KeyboardEnabled` check again. Hud deliberately follows `UserInputService.PreferredInput` instead:
it re-scales live when a player switches input, which a one-shot device check can't do.

## Studio / testing

Nothing to set up. Test with the Studio device emulator: a phone profile has no keyboard, so `TouchOnly()` is true.
