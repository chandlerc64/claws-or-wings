# Tutorial guide pointer art (DF3 palette)

These replace the kit images in `GuidePointerConfig`. Every image is white or greyscale on alpha, with no coloured
or black outline, so the config tint becomes its colour. Rebuild them with `python make_guide_art.py`.

| File | Size | Used as | Tint |
|---|---|---|---|
| `chevron.png` | 512x512 | `Arrow.Texture` (Beam "Chevrons", Wrap, 3.4 studs per tile, 4.4 wide). Points DOWN the image; the top/bottom rows are fully transparent, so the wrap has no seam. | `Arrow.Colors` BONE 226,212,186 |
| `marker_down.png` | 256x256 | `Marker.Icons.Down` (under "HERE", drawn about 65x65 px) | EMBER 235,150,80 (see below) |
| `marker_up.png` | 256x256 | `Marker.Icons.Up` | EMBER |

`preview.png` shows them tinted over night (20,16,30) at their in-game size.

**One code line is needed for the marker.** `GuidePointer.new` creates the icon `ImageLabel` without `ImageColor3`, so
the icon is drawn untinted. Today that shows the kit's blue arrow; with these images it would be bone-white. To tint it
ember like the "HERE" text, add `ImageColor3 = M.Color` to that `ImageLabel` (Shared/Modules/GuidePointer.luau, the
`self.Icon = Ui.Make("ImageLabel", ...)` line).
