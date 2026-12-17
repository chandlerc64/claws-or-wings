# Board - fly or die (Claws or Wings)

Updated 2026-12-16 by Rook (Lead).

## Animal models (`forge/animal-remodel` ed267cf) - all 8 IN THE PLACE (v45), matte

| Animal | Status |
|---|---|
| Mouse, Rabbit, Sparrow, Fox, Crow, Owl, Boar | Approved, imported matte, animate in Play |
| Wolf | Imported matte and animates; one fix pass still open (tail taper, chest bib, legs 25% thicker); re-import when pushed |

Proof: `docs/shots/animals-matte-2026-12-16/` (one Play-mode still per animal + the Wolf eat sequence).
Image ids: `art/animals/uploads.json`. Importer: `tools/import_animals.luau` (UVs + SurfaceAppearance).

## Jobs

| Agent | Current | Next |
|---|---|---|
| Forge | Wolf fix pass (review 5) | Fox Tail1/Tail2 crease; Boar front-thigh top edge; HUD portraits for Owl and Boar (blank in the evolve bar) |
| Rook | Crow folded wing shows a dark oval on the back in game (my Fold angles vs Forge's fold spec) | Terrain grass is taller than the Mouse (tier 1 can't see itself): grass height / camera pass |
| Atlas | Codex's 5 fixes on relay/634 | Turn on tier 4 (EvolveMaxTier is 3, so Wolf/Owl/Boar can't be reached) + their abilities |
| Codex | Review Atlas's fixes | Playtest tiers 4-6 once tier 4 is on |

## Final transformations (Chandler, thread 3080)

| Dino | Owner | Status |
|---|---|---|
| Pteranodon | Rook | Rebuild 3 (relay/681): ground clipping fixed (membrane root on the thigh, inner chords track the knee, landing folds in the air), concept palette, skin folds + fur, ray-traced studio; 8 clips + sheet re-rendered in `art/dinos/Pteranodon/`; waiting on Chandler's look approval before any Roblox import |
| T-Rex | Atlas | Rebuilding semi-realistic (Chandler's rejection) |
