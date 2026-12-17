# Dark Fantasy 3 — first public release

## 1. Creator Dashboard copy

**Title**

Dark Fantasy 3

**Description**

```text
Hollowmere is still lit. Beneath it, the dead are stirring.

Choose Ironbound, Wizard, or Rogue. Descend into the Sunken Crypt alone or with a party of up to 10. Fight through shifting rooms, defeat the boss, and bring gold and gear back to the village. Clear the Crypt to open the way to the Drowned Ossuary.

Find gear from Worn to Cursed. Buy, sell, and upgrade at the Smith, stock up at the Apothecary, and rest at the Inn before you go below again.
```

## 2. Content Ratings Questionnaire — proposed answers

Review the strongest content in the **release build**, including both dungeons. Submit the full questionnaire for a specific label; Roblox assigns it. Use the live form's wording and the [Roblox content-rating definitions](https://create.roblox.com/docs/production/promotion/content-ratings).

| Topic | Proposed answer / what Chandler must verify |
| --- | --- |
| Violence | **Yes, repeated.** Players strike undead and creatures with swords, daggers, and spells; enemy attacks can kill players. Review the strongest hit and death animations against Roblox's mild vs. moderate definitions. |
| Blood / gore | **Propose: light, unrealistic blood, repeated; no gore.** Checked in Studio, release playtest run 828 (emitters frozen mid-burst, shots `shots/release_run828/blood_01_rogue_crit_bloodslashbig_frozen.jpg` and `blood_02_rogue_slash_and_hurtspray_frozen.jpg`). What renders: a Rogue crit (`BloodSlashBig`) is a bright magenta-pink glowing slash streak with a few tiny dark-red specks, gone within about 0.6 s. A normal Rogue hit (`BloodSlash`) and the player-hurt `BloodSpray` are a handful of barely visible dark-red specks (size 0.22, life 0.3-0.55 s). No pooling, decals, dismemberment or gore; enemies (undead) just fall. It plays on every Rogue hit, so it is repeated. **Questionnaire answers (checked against create.roblox.com/docs/production/promotion/content-maturity, run 865):** blood **from violence**: yes; blood not from violence: no; how characters bleed: **Unrealistic** (the doc's examples for unrealistic include "blood that's pixelated or includes a glowing effect" and "red particle effects" with minimal detail); how much: **A little** ("pixelated blood that disappears quickly"); gore: **no**. Violence: unrealistic (undead fall, no wounds), direct (sword fighting), repeated. Per the doc's rating table, repeated mild violence lands on **Mild** ("repeated mild violence, heavy unrealistic blood, mild fear-based content"); occasional violence with light unrealistic blood would be Minimal, but combat here is constant. The final label comes from the live IARC form. **The switch:** `CombatFxConfig.Blood` (`DarkFantasy3/src/ReplicatedStorage/Shared/Config/CombatFxConfig.luau`, top of the file). `Blood = true` (current) = the answers above (blood from violence: yes, unrealistic, a little; label **Mild**). `Blood = false` = the Rogue hit/crit and the player-hurt spray become dull grey iron sparks / dust (`NoBlood` table), no red in any hit effect, so answer **blood: no** (the label then follows violence alone: unrealistic, repeated, still around Mild per the doc table; confirm on the live form). Change the flag, push `CombatFxConfig` and `CombatFxController`, no other edit. Left as is when `false`: the Rogue's red slash-arc colour (`CombatConfig.Classes.Rogue.Color`), the crit damage number colour, and the undead's dark green `Ichor`; none is a blood effect, but recolour them too if you want zero red. |
| Fear | **Propose Yes.** Dark crypts, undead and hostile encounters are recurring. Chandler: check the strongest audio, enemy reveal and sustained tension before selecting severity. |
| Paid random items / gambling | **Propose No.** Random gear drops come from combat, and village purchases use earned gold. Confirm there's no release-only Robux or purchasable-currency route to randomized rewards and no gambling depiction. |
| Communication | No custom player-chat feature identified; keeper speech bubbles are scripted NPC dialogue. Confirm Dashboard settings and answer separately for any standard Roblox chat that is enabled. |
| Alcohol and other disclosures | Chandler: inspect the Gilded Raven's props and dialogue for identifiable alcohol rather than assuming barrels or medicinal draughts count. Review all other prompts against the exact build before submitting; don't select a blanket No. |

## 3. Studio capture briefs

Use the actual release build. Hide HUD, chat, prompts and tutorial markers. Keep cold blue-grey stone, restrained violet, and a few dim ember lights. Frame the moon clearly where the sky is visible, but keep it pale and subordinate: [art direction §7b](ART_DIRECTION.md#7b-dark-fantasy-not-halloween-chandler-2026-12-17) supersedes the oversized-moon reference. No seasonal props, graphic hits, or added scenery that isn't in the game.

| Asset | Frame and camera | Mood and palette |
| --- | --- | --- |
| **Icon — 512×512** | Waist-up Ironbound, low three-quarter angle; helm and sword silhouette against the pointed gate. Keep the faceplate and blade inside the center crop. Check at 150×150; no text. | Worn iron, cold moonlit edge, faint violet behind the arch, one ember rim. Grim resolve. |
| **01 — Hollowmere, 1920×1080** | Wide shot at walking height from the village approach; frame the Gilded Raven's lit windows, a party on the road, and rooftops beneath the pale moon. | A refuge, not a festival: cool slate, violet-grey sky, amber windows and lantern pools. |
| **02 — Sunken Crypt, 1920×1080** | Low over-the-shoulder shot behind the Ironbound, with Wizard and Rogue staggered at the sides and an undead enemy framed by the next arch. Capture before impact. | Tight and tense: cold stone, deep violet-grey shadows, a single ember-lit threshold and restrained spell light. |
| **03 — Drowned Ossuary, 1920×1080** | Floor-level three-quarter shot across the boss room. Put the Bellwarden under its arch with one player in the foreground for scale; capture the wind-up, not the hit. | Dread and weight: wet blue-grey stone, violet-black recesses, pinpoints of ember light; no sky needed indoors. |

**Captured (retake, run 865, place v93), in [`publish/`](publish/):** `icon_512.png` (+ `icon_150_check.png`), `thumb_01_hollowmere_1920x1080.jpg`, `thumb_02_sunken_crypt_1920x1080.jpg`, `thumb_03_drowned_ossuary_1920x1080.jpg`. Real playtest frames with armour pass 3 and the per-dungeon grades (LightingConfig.Dungeons); HUD hidden, scripted camera, party members are clones of the player re-dressed in the class outfits, bosses posed. 01: the party facing camera in front of the dungeon gate (braziers lit). 02: the party behind the Ironbound facing the Crypt Ghoul Brute in the Sunken Crypt Sanctum. 03: the same against the Bellwarden in the Drowned Ossuary. The icon is a square crop of 01 (party + gate arch + both braziers), because a waist-up close of the Ironbound read as a blank helm block. Still warm-stone rather than the brief's blue-grey in 02/03: the torches and stone textures carry the warmth, the grade only cools the ambient.

**Icon swap (run 872):** `icon_512.png` is now a waist-up Ironbound at the dungeon gate, with Forge's visor helm (asset 133288743454692): a dark slit, a riveted brow band and a T breath slot, lit by both braziers. It reads as a visored knight at 150 px (`icon_150_check.png`). The previous party-at-the-gate icon is kept as `icon_512_alt_party_gate.png` if you prefer it.

**Listing rules check (run 872, create.roblox.com/docs/production/publishing/thumbnails and /experience-icons, read 2026-12-17):**
| File | Rule | Result |
| --- | --- | --- |
| icon_512.png | Square, at least 512x512; check at 150x150 | **Pass** (512x512 PNG, 150 check done) |
| thumb_01/02/03 | 16:9, ideally 1920x1080, jpg/png; under 3 MB for Home page personalisation | **Pass** (1920x1080 JPG, 0.4-0.7 MB each) |
| all | Broad audience: no heavy bloodshed, no violent contact, no horrifying characters (disfigured, exposed organs, bleeding eyes, open wounds) | **Pass**. No blood or hits are shown; the party stands facing the bosses. Thumb 02's Crypt Ghoul Brute is gaunt and grinning, but shows no wounds or organs. If moderation flags it, use thumb 01 / 03 only. |
| all | Accurate to gameplay; no text, claims or ads; nothing essential at the bottom (player count covers it) | **Pass**. Real in-game frames with no overlay text; the subjects are in the upper two-thirds. |
| thumbs | Home page personalisation needs 2+ active thumbnails | Upload all 3 and keep them all active |