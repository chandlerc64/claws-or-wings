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
| Blood / gore | **Propose: light, unrealistic blood, repeated; no gore.** Checked in Studio, release playtest run 828 (emitters frozen mid-burst, shots `shots/release_run828/blood_01_rogue_crit_bloodslashbig_frozen.jpg` and `blood_02_rogue_slash_and_hurtspray_frozen.jpg`). What renders: a Rogue crit (`BloodSlashBig`) is a bright magenta-pink glowing slash streak with a few tiny dark-red specks, gone within about 0.6 s. A normal Rogue hit (`BloodSlash`) and the player-hurt `BloodSpray` are a handful of barely visible dark-red specks (size 0.22, life 0.3-0.55 s). No pooling, decals, dismemberment or gore; enemies (undead) just fall. It plays on every Rogue hit, so it is repeated. **Questionnaire answers (checked against create.roblox.com/docs/production/promotion/content-maturity, run 865):** blood **from violence**: yes; blood not from violence: no; how characters bleed: **Unrealistic** (the doc's examples for unrealistic include "blood that's pixelated or includes a glowing effect" and "red particle effects" with minimal detail); how much: **A little** ("pixelated blood that disappears quickly"); gore: **no**. Violence: unrealistic (undead fall, no wounds), direct (sword fighting), repeated. Per the doc's rating table, repeated mild violence lands on **Mild** ("repeated mild violence, heavy unrealistic blood, mild fear-based content"); occasional violence with light unrealistic blood would be Minimal, but combat here is constant. The final label comes from the live IARC form. If you'd rather answer no blood at all, swap the Rogue `HitFx`/`CritFx` to the non-blood sparks before publishing. |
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

Upload one icon and these three thumbnails in order. [Icon specs](https://create.roblox.com/docs/production/publishing/experience-icons) · [Thumbnail specs](https://create.roblox.com/docs/production/publishing/thumbnails)

## 4. Launch server settings

In the start place's server settings, set **Maximum Players: 20** and **custom Social Slots: 2**. Keep the separate in-game **party cap at 10**. The reserved slots leave 18 spots for regular fill while allowing joins through social connections up to the hard cap. Test two simultaneous runs before settling on 20; check both join behavior and performance, especially on phone. [Roblox server size and social slots](https://devforum.roblox.com/t/experience-join-improvements-server-size-join-queues-and-social-slots-reservations/2294621)

## 5. Publish-day checklist

- [ ] Verify the owner and target start place **81079930569057**. Record the tested place version and the previous good version for rollback.
- [ ] Complete the [release playtest](PLAYTEST.md) on the release candidate. Use a fresh test save and an experienced save. Confirm solo and party runs, boss rewards, return to the village, gear and gold after rejoin, Ossuary unlock, and phone controls. Record failures and resolve release blockers before continuing.
- [ ] Paste the title and description. Upload the approved icon and thumbnails and check the actual listing crops after moderation.
- [ ] Submit the questionnaire and verify the resulting label and audience. Confirm the owner's age check and account eligibility in Creator Dashboard. If targeting Kids/Select, verify the additional ID/age verification, 2FA, fee/subscription and evaluation requirements; don't assume younger players have access on day one. [Audience requirements](https://create.roblox.com/docs/production/publishing/kids-and-select)
- [ ] Save the server settings. Publish the tested place version in Studio, then have Chandler set the experience to **Public** in Creator Dashboard and confirm the intended audience. [Publish and release steps](https://create.roblox.com/docs/production/publishing/publish-games-and-places)
- [ ] Join from the public listing with an eligible non-admin account. Confirm onboarding, party join, a Crypt clear, return and saved rewards. If joining or progression breaks, take the experience private while investigating or restore the previous good version and retest. Record the release version, public URL, label and smoke-test result in [NOTES.md](NOTES.md).
