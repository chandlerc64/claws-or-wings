# Notify (core)

The game's one notification system. It is harvested from Steal Treasure's NotifyController and
Emphasis, plus a small NotifyService for the server side. Never build a one-off banner or toast panel
anywhere else.

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/NotifyConfig.luau` | timings, stack layout, template/label look, emphasis colours, sounds, header |
| `ReplicatedStorage/Shared/Modules/Emphasis.luau` | `Em`, `Paint`, `Gradient`, `Colors`, `Escape` (same on server and client) |
| `ServerScriptService/Game/Services/NotifyService.luau` | `Send(player, text, kind?)`, `Announce(text)` |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/NotifyController.luau` | `Toast`, `Dismiss`, `Em` |

## API

**Client**

- `NotifyController.Toast(text, kind?, sticky?, header?) -> toast`. With the Loading system installed, a toast made
  while the join screen is up is returned at once but shows (grows in, plays its sound, starts its timer) only on
  `LoadingController.WhenDone`.
  - `kind` is `Success`, `Warning`, `Error`, `Info` or `Announcement`. It picks the sound.
  - A `sticky` toast stays until you call `Dismiss`. It is pinned at the top of the stack and never
    pushed off.
  - `header` adds a big title above the toast, for example `"TUTORIAL:"`.
  - Update the message live through `toast.Text.Text`.
- `NotifyController.Dismiss(toast)`.

**Server**

- `NotifyService.Send(p, text, kind)`.
- `NotifyService.Announce(text)` sends to everyone and plays the announcement sound.

**Both sides:** `Emphasis.Em("Gold Chest", "Success")` returns
`<font color="#78ff82"><b>Gold Chest</b></font>`.

## Bridges

Declared in `NotifyConfig.Bridges`.

- `Notify` (S->C): `{ Text, Kind }`.
- `Announcement` (S->C, all players): `{ Text }`.

## Config knobs

- Timing and stacking (shipped in Steal A Halloween Egg): `Duration` 2.2, `Max` 2, `Top` 4 (just under the
  topbar), `Gap` 4, `Grow` 0.35, `Shrink` 0.25.
- Phones: while a window is open the stack slides to `MenuTop` 64 (under the window's header) in `MenuMove` 0.2 s.
  Sticky toasts hide while any window is open.
- Layout: `Holder` (900x600 design px) and `DisplayOrder`.
- Look: `Template` / `TemplateScale` (720 / 1080) or `Label` (542x69 design px = Preston's 813x104 1080p template,
  GothamSSm Bold, the UI pack font, Color, Stroke 0.06 ScaledSize).
- `Banner = { Size, Y, DisplayOrder }`: `NotifyController.Banner(text, { PopFrom, In, Hold, Out, OutScale })`, one
  big centred message (pops in, holds, grows out while fading) for rare server events.
- Colours and sound: `Emphasis` colours, `Sounds` per kind, `Header`.

## Studio requirements

None by default; the look is built in code. To use a hand-designed label, set
`Template = { "Notification", "Template" }`: a TextLabel inside a `StarterGui.Notification` frame
(Visible = false; StarterGui keeps the authored copy, every toast clones it). `TemplateScale` maps the
template onto the 1280x720 design (720 / 1080 for a label sized at 1080p).

## Style rule (house style)

**Only notify what the screen doesn't already show.**

- Cut in Steal Treasure: "Equipped X", "hotbar full", "walk it to a pad", and countdowns that are
  already visible.
- Kept: purchase success, not enough cash, banked item, hands full, rare-find announcements.
- Emphasise the key words with `Em`.

## Traps

- The holder is Fit-scaled about its own top-centre anchor. Never put the responsive UIScale on the
  full-screen ScreenGui.
- The engine honours only one UIScale per GuiObject. The "Grow" UIScale lives on each toast slot, not
  on the Fit holder.
- Escape user text (player names) through `Emphasis`. It escapes `& < >`, because raw `<` breaks
  rich text.
