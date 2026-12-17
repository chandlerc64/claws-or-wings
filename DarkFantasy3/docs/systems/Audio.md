# Audio

Sound effects and background music. Harvested from Steal Treasure's SoundController /
MusicController. All asset ids are the proven ones from that game.

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/SoundConfig.luau` | master Volume, `Sounds[name] = { Id, Volume, Pitch? }`, Buttons, MaxLifetime |
| `ReplicatedStorage/Shared/Config/MusicConfig.luau` | Volume, Fade, Check, SettingKey, Default, Folder, Rules, Moods |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/SoundController.luau` | `Play(name, at?, pitch?)`, UI click hook, button audit |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/MusicController.luau` | mood picker + crossfade + playlists |

## API

- `SoundController.Play(name, at?, pitch?)`: plays 2D, or 3D when parented to a part or attachment.
  An empty id is silent. Each Play makes a new Sound, which destroys itself on `Ended` or after
  `MaxLifetime`.
- `MusicController.SetOverride(mood?)`: forces a mood, for example an area's own music or a boss fight.
  `nil` returns to the rules.

The mood is picked in this order:

1. the override;
2. the first `Rules` entry whose player attribute is truthy, or equals its `Equals` (for example `Chased` -> `Chase`,
   `{ Attribute = "World", Equals = 2, Mood = "Halloween" }`);
3. `Default`.

The playlist of a mood is the Sounds in `SoundService.<Folder>.<Mood>` when that folder has any, else
`Moods[mood].Tracks`. Put candidate tracks there so the designer can preview them in Studio and delete the
ones they don't like (Steal A Halloween Egg).

The button audit: every GuiButton in PlayerGui that `Ui.Feel` didn't hook (Studio-made buttons, raw
TextButtons) gets the press feel and the Click sound. `Ui.Feel` marks its buttons with the `Feel` attribute;
ScreenGuis whose name starts with a `Buttons.Skip` prefix (Topbar, Cmdr, Freecam) are left alone.

## Bridges

None.

## Config knobs

- `SoundConfig.Volume` (master) and the per-sound `Volume` / `Pitch`; `Buttons = { FeelAttr, Skip }`.
- `MusicConfig`: `Volume` (SoundGroup), `Fade`, `Check`, `SettingKey` (default `MusicOff`), `Default`,
  `Folder`, `Rules` (`{ Attribute, Equals?, Mood }`), `Moods[name] = { Volume, Tracks }`.

## Studio requirements

None. Every sound is created at runtime, and the "Music" SoundGroup goes in SoundService. Optional:
`SoundService.MusicTracks.<Mood>` folders of Sounds as Studio-edited playlists.

## Traps

- Use audio that is public or owned by the game's owner. APM Music and DistroKid tracks are licensed for
  every experience. If the game moves to a group, check that private uploads still play.
- Keep stings gentle. Long orchestral reveal stings read as far too intense (house style). Use short chimes.
- A frequently repeated sound (an income tick) needs a very low volume. The ids here are tuned
  (Income 0.06).
- Moving between zones shouldn't restart the music. Only change mood when the mood actually differs;
  the controller compares against the current mood.
