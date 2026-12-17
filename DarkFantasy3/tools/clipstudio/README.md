# ClipStudio

Turns Studio playtests into vertical TikTok/Shorts clips. Claude films and edits; a human posts, adding the trending
sound and TikTok's text-to-speech voice in the app (that's where sounds are licensed and how the For You page picks clips up).

| File | Job |
|---|---|
| `CamShots.luau` | Scripted camera moves (orbit, dolly, follow, HUD hide). Paste the source into the **Client** datamodel with execute_luau; it installs `_G.CamShots`. |
| `rec.sh` | Records one window with ffmpeg gdigrab: `sh rec.sh "<Place> - Roblox Studio" 12 raw/a.mp4` |
| `clip.js` | `node clip.js spec.json`: cuts segments, crops 9:16, punch-in zoom, speed, xfade transitions, captions, writes 1080x1920 at 60 fps. The spec format is in the file header. |

## Filming a shot
1. Studio on the 2560x1440 monitor, **not minimized**. A minimized window stops rendering and gdigrab records black.
2. Start a playtest, then install CamShots in the Client datamodel.
3. Start `rec.sh` with `run_in_background`, then fire the move (`_G.CamShots.orbit(workspace.Boss, 40, 15, 8, 0.4)`)
   and the gameplay you need (server-side spawns, client-only attributes for visuals that must not touch saves).
4. Measure the viewport `box` once from a frame (`ffmpeg -ss 2 -i raw.mp4 -frames:v 1 f.jpg`) and reuse it in every spec.
5. Check 2 frames of the output before handing it over.

## Gotchas
- execute_luau resets CameraType between calls, so CamShots re-forces Scriptable every frame from a RenderStep bind.
- Put `-t` after `-i` for gdigrab (before it, it hangs).
- If a window title has an emoji (e.g. "Steal a Halloween Egg [🎃]"), `title=` won't match. Record the desktop region
  instead: `-offset_x 0 -offset_y 0 -video_size 2560x1392 -i desktop` (Studio maximized on the primary monitor).
  The viewport box at that size with the default panels is `[440,168,1694,1148]`.
- Server-side shot direction: a temp Script in ServerScriptService that requires the live services and waits on a
  `Go` attribute. Teleport the player AFTER Go (the spawn or intro moves them on load), then trigger, then drive
  `Humanoid:MoveTo` in a loop.
- Dev saves are maxed: override `WalkSpeed` every tick to just above the chaser's speed, or no chase reads on camera
  (too slow and they get caught).
- In the follow cam, snap the smoothed target when it jumps more than 60 studs, so a teleport doesn't smear across the frame.
- To get native vertical framing, use Studio's device emulator in a portrait phone preset. That also films the
  mobile HUD, which matches what most viewers play on.
- Default captions are Impact, upper-case and outlined, at the top or bottom third (POV clips). The house montage
  style is one lowercase Arial line instead: `"style": { "font": "Arial", "size": 62, "outline": 4, "marginV": 380, "upper": false, "pop": false }`.
  Render a no-text copy too, so the poster can use TikTok's native text.
- To open game menus on camera, click the HUD buttons with Studio MCP `user_mouse_input` (`instance_path`).
  A `require` from execute_luau gets a fresh module instance, so a controller's registered menus aren't there.
- Scroll-wheel input doesn't scroll ScrollingFrames under the mouse, so film menus at their default scroll.
- Montage feedback (Preston): ~1-1.5 s shots, not 0.5 s; creatures must FACE the camera (orbit around the model's
  pivot LookVector, ±0.3-0.4 rad, radius ~0.75x size+6 for guardians in nooks); hide clutter such as offline cash piles
  and name tags; show a big zone run-through as ONE continuous flight, not cuts; don't spoil the final boss.
- Native vertical: un-maximize Studio and SetWindowPos it to 1520x1392 at 0,0 (keep it topmost while filming). The game
  viewport becomes ~640x1136 (9:16) at offset 448,176, the HUD lays out for portrait, and menus fit the frame. Punch in
  (zoom 1.7) on menus in the edit. SendUserFile caps at 30 MB, so send crf-24 preview copies.
- Zone fly-throughs: constant speed (ease only the first and last 6%), lateral drift of 6 studs or less, look straight down
  the lane about 120 studs ahead, and no speed-up in the edit. Preston found ~230 studs/s with a Quad ease and 22-stud
  weaving too fast and swingy; ~145 studs/s steady was right.
- Always crop out the Roblox top bar (menu/chat/mic buttons, top-left). For the portrait 640x1136 viewport use
  `"box": [18, 66, 604, 1070]` (still 9:16). For landscape footage, keep the 9:16 crop's x far enough right that it
  misses the top-left corner.
- TikTok's own font: `fonts/TikTokSans-Bold.ttf` (OFL, a static wght-700 instance of Google Fonts' TikTok Sans). In ASS use
  `Fontname: TikTok Sans 12pt`, Bold -1, and pass `fontsdir=<that folder>` to ffmpeg's subtitles filter. ~76 px reads as
  "medium" on 1080x1920; keep top text at marginV ≥ 300 so TikTok's Following/For You bar doesn't cover it.
