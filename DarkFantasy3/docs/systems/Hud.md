# Hud

A lean HUD **designed for the game** and built from GameUI pack COMPONENTS (`UiPack/Widgets`: `Square`, `Wide`,
`Offer`, `Gift`, `Cash`, `Chip` + `Parts.StatRow`). The pack's own HUD is a style library, never a layout to
fill: every element exists because the game has that feature, and no pack slot is repurposed (no level bar as
rebirth progress, no +5/+10/+25 buttons as cash packs, no season pass / stock shop / friend boost). Harvested from
Fruit Farm's "lean" HUD, then polished in Steal A Halloween Egg (touch scale, stat "+" / money rows, live labels,
change-only status writes) and +1 Log Rolling (button groups, pass ON / OFF switches, ShowWhen, MaxWidth, icon
fit, Hold / Release).

```
[Gift in 3:12 ]                    (Rewards: labelled by the next playtime gift)
[    Shop     ]
[R][C][I]                          (Rebirth / Codes / Index squares, the installed ones packed left)                    (Settings = TopbarPlus icon, Topbar system)
12 gems
$786 [+]                           [chip][chip]
```

## Standing rules (every game)

- Main menu buttons are **vertically centred on the left edge** (`Groups.Left` AnchorPoint (0, 0.5), Y 0.5).
- **Hide the HUD buttons while any window is open** (`HideOnMenu`: the groups slide off their edge).
- Bottom-left shows **only the main currencies**, packed tight, at the pack's proportions (cash ~0.08 of the
  screen height, never huge). "+$N" floats pop right of the cash row; the **first value after the save loads
  snaps** (no count-up, no float).
- Status chips (timers, live events) sit **bottom-right**. The right edge (`Groups.Right`) holds the Tracker
  system's squares and any right offer column.
- Utility and inventory buttons (Settings, inventory toggles) are **TopbarPlus icons** (Topbar system), never
  HUD squares.
- **Locked features keep their normal colour** (never grey). A click toasts why it is locked (Notify), and
  reaching the unlock toasts once more (`Lock` + `Locks`).
- **No default HUD** (Preston 2026-10-26: "there honestly should be no default hud just what I ask in the build"):
  `HudConfig.Buttons.Left` is empty and `Cash` is nil out of the box. Add only the buttons, stats and chips the user
  asked for in this build; the diagram above and the commented examples in HudConfig are a menu to copy from, not a default.
- **Bigger on phones**: the `Touch.Groups` grow by `Touch.Scale` 1.3 while the preferred input is touch (Preston,
  2026-10-14). Stats / Status stay put: the thumbstick and jump button live under the bottom corners.

## Files

- `ReplicatedStorage/Shared/Config/HudConfig.luau`: `Groups` (+ `MaxWidth`, `Pack`), `Touch`, `Buttons`, `PriceText`
  ("ONLY %s"), `OfferIconScale` 0.62, `Locks`, `Stats`, `Cash`, `StatIcon` 1.15, `HideOnMenu`, `Count`, `Float`, `Hold` (2 s cap on a "StatHold"), `Status`.
- `Controllers/HudController.luau`: groups (`HudController.Group(name)`), every `Buttons` group, badges, locks,
  hide-on-menu, touch scale. `HudController.Button(name)` returns a built button (and builds the HUD first if a
  game controller asks before `Start`). `HudController.Attention(name)` returns a button's Attention.
- `Controllers/HudStatsController.luau`: stat rows + the cash count-up and floats.
  `HudStatsController.Hold(attribute, maxSeconds)` freezes a stat's shown number (while reward icons fly into it);
  `Release(attribute, time?)` counts it up to the real value. A hold expires on its own. Systems that must not
  require Hud (Rewards' free claims) use the ClientState events instead: `"StatHold"(name)` holds the stat whose row
  is called `name` (a `Stats` Name or `"Cash"`, i.e. the fly target gui's Name) for at most `HudConfig.Hold` (2 s),
  and `"StatRelease"(name)` counts it up. Emit the hold when the claim is SENT (the attribute may replicate before
  the reply) and the release on the first icon landing (`UiPack.ClaimBurst` `OnArrive` n == 1).
- `Controllers/HudStatusController.luau`: bottom-right timer chips; `HudStatusController.Row()` for a game's own chips.

## Layout

Groups are transparent frames in ScreenGui `Hud` (`UiPack.Hud()`), sized as a share of screen HEIGHT
(`SizeConstraint RelativeYY`) so they keep their shape on every device; Position is screen scale. Each element's
`Box` is a share of its group. Paths are `Hud.<Group>.<Name>`: `UiPackConfig.Targets` (purchase / claim
celebrations fly there) and `TutorialConfig.Gates` use them.

A group with `Pack = { Row, Gap, Square, Squares }` (the shipped `Groups.Left`) places its buttons itself, so its
defs take no `Box`. Only the **installed** buttons are laid out, in list order: a `Wide` (or any non-Square
widget) takes a whole row; consecutive `Square`s share a row left to right, up to `Squares` per row, each `Square`
wide, with the leftover width split evenly between them. `Row` / `Gap` are shares of the full group height
(`Size` = the height with every row present). Empty rows collapse and the group shrinks about its anchor, so the
column stays centred on the left edge and every button keeps its size. Touch scaling still applies (a UIScale on
the group). With all three optional systems the shipped boxes are Rewards (0, 0, 1, 0.278), Shop (0, 0.361),
squares at x 0 / 0.351 / 0.702, y 0.722, 0.298 x 0.278. Without Rewards, Shop and the squares close up; with only
Index, it sits in the left slot under Shop.

## Button defs (`Buttons.<Group>`)

`Name`, `Widget` (`"Wide" | "Square" | "Offer" | "Gift"`), `Text`, `Color` (UiPackConfig palette), `Icon`, `Box` (not in a Pack group), one
action, and options:

- `Menu` (+ `Tab`): toggles that ClientState menu (`ClientState.OpenMenu(Menu, Tab)`).
- `Buy`: a ShopMath key to prompt (Shop system). `Price`: a ShopMath key whose Robux price fills an Offer / Gift.
- `Fire`: a bridge name fired with `{}` (a game action its server handles).
- `HideWhen`: a player attribute that hides the button while true (bought offers, owned passes).
- `ShowWhen`: a player attribute that must be set for the button to show (a mode's HUD).
- `Label`: a ClientState event whose text retitles the button (a live countdown).
- `Owned = { Attribute, Event, On, Off }`: once that pass attribute is true the button is a switch: a click emits
  the ClientState `Event`, the label reads `On` / `Off` from attribute `<Attribute>On` (painted Green while on)
  and the price line hides. The game's server owns the toggle attribute.
- `Badge`: a ClientState event name; its count shows on the red "!" bubble (Rewards emits `"RewardsReady"`).
- `Lock`: a key of `Locks = { Attribute, Min, Locked, Unlocked }` (unlocked once the attribute >= Min).
- `Needs`: a controller name; the button is built only when that optional system is installed. The shipped
  Rewards button and the Rebirth / Codes / Index squares use it; the Left group packs (below), so a missing one
  leaves no hole.
- `Attention = { Look, When? }`: an `AttentionConfig.Looks` look (Attention system). It is on while player attribute
  `When` is true, and always on without `When`. `HudController.Attention(name):Set(on)` drives one from game code.
  The button is centre-anchored on its Box because the rays are a sibling placed at its Position.

## Stats / Cash / Status

- `Stats = { { Name, Attribute, Icon, Text, Format?, Max?, Money?, Float?, Plus?, Box } }`: the main currencies
  only. `Money` formats as cash, `Float` floats every gain, `Plus = { Menu, Tab?, Color, Size }` puts a small "+"
  on the icon. With `StatIcon` each icon is as tall as its rendered number x 1.15.
- `Cash = { Attribute, Menu?, Tab?, Box }`: its "+" opens `Menu` on `Tab` (no Menu = no "+"). `Cash = nil` when the
  game's money is a `Money` + `Float` stat row.
- `Status.Chips = { { Name, Attribute, Icon, Text, Gradient?, Menu?, Tab?, Size } }`: shown while the attribute
  (a server-time "until" timestamp) is ahead, captioned with the clock (`NumberFormat.Clock`).
- Make sure the server mirrors each attribute (`DataConfig.Attributes` or `DataService.AddAttribute`).

## Bridges

None. Everything is read from player attributes and ClientState events.

## Traps

- Never index a pack child called `Name` with a dot (`button.Name` is the property); use `UiPack.SetLabel`.
- `Offer` / `Gift` need a `Price` (a ShopMath key).
- A held stat drops changes until its release: always pair a "StatHold" with a "StatRelease" (or rely on the
  `Hold` cap, e.g. a rejected claim). One release frees the stat even if two claims held it (CLAIM ALL); the later
  icons then just pop the already-updated stat.
- "StatHold" names a stat by its row Name, not its attribute: a name with no row (the stat is not on the HUD) is ignored.
