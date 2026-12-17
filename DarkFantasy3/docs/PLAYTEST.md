# Dark Fantasy 3 - release playtest (plan item 13)

The pass Chandler and @codex-3 play before Chandler publishes. Every stop has steps, what correct looks like, what to
screenshot, and a checkbox. Tick a box only when you saw it with your own eyes in a playtest with the Studio window
visible. When a stop fails, write one line under it: what you saw, and the shot's file name.

- **Place:** Dark Fantasy 3, 81079930569057, at **v80 or later**. Write down the version you test: `v____`.
- **Shots:** save them to `docs/shots/playtest_<yyyy-mm-dd>/`, named `<stop>_<what>.png` (e.g. `06_tavern_window.png`).
- **Admin console:** F2 (Cmdr). The commands used below are `tutorial`, `getdata`, `setdata`, `resetdata`,
  `givecash`, `givegear` and `outfit`.
- **Camera:** first person by default. **V** toggles third person.
- **Combat:** left click attacks, right click (or **Q**) uses the class skill. Hold the skill as Ironbound to block.
- **Other keys:** **G** opens the Gear window, **E** talks to a keeper, **Z** / **X** drink a health / mana potion.
- **Phone:** STRIKE / SKILL buttons on the right, the thumbstick bottom left, and the potion squares above the health
  bar.

## Before you start

- [ ] **Studio renders properly.** The town shows textured stone, wood and grass.
  - **Known caveat (NOTES 22d):** if surfaces render **white or grey**, restart Studio before judging any art. This
    is a stale GPU session after the PC's display slept.
  - If Studio shows no frames at all, move the mouse once: the display may be asleep.
  - Wizard / Voidcrystal outfit textures rendering grey is the same symptom. Re-check them after the restart
    (stop 18).
- [ ] **Two test saves.**
  - **New player:** use a test account, or run `resetdata <player>`. resetdata wipes that save and kicks the player.
    Never run it on Chandler's own save unless you've first run `getdata me` and kept the output, so `setdata <player> <field> <value>` can
    put it back.
  - **Veteran:** Chandler's own save, which has both dungeon clears.
- [ ] **Output window open,** filtered to errors. **Any red line from game scripts fails the stop you're on.** Copy the
  line into the notes.

---

## 1. Spawn and class pick

1. Join with the **new-player** save.
2. Wait 1.5 s: the Class window opens by itself.
3. Pick **Wizard**.
4. Close the window, then open it again from the topbar **Class** button. In first person the mouse is locked: hold **Left Alt** to free it for the topbar (CameraConfig.FreeMouseKey); in third person (V) it is free anyway.

**Correct:**
- You spawn in the village and nothing is floating or sunk.
- The Class window shows Ironbound / Wizard / Rogue, each with an icon, stats and Choose.
- After the pick, the Wizard row reads a grey **Current**, the staff is in your hand and the Wizard armour is on.
- With the veteran save, the window does **not** open on join.

**Shots:** `01_class_window.png`, `01_wizard_picked.png`

- [ ] First join opens the Class window, and the pick sticks (Current, weapon and outfit change)
- [ ] The veteran save doesn't get the window on join

## 2. Tutorial: STEP line, beam and marker art

Use the new-player save, right after stop 1. To replay it at any time, run `tutorial me` (or `tutorial me Dummy`
for a given step).

1. Read the line at the top centre.
2. Follow the beam to each target, through all five steps:
   1. class
   2. dummy x3
   3. Smith or Apothecary
   4. gate
   5. clear the crypt
3. Tap **SKIP** once (PC first person: hold **Left Alt** while clicking); it turns red **SKIP?**. Wait 3 s and it reverts. Don't skip on this run.
4. On a second test save: tap SKIP, then SKIP? within 3 s.

**Correct:**
- **The line:** gold "STEP n / N" over the step text, key words in ember. It sits fully **below** the top bar: the
  Class / Gear buttons never cover it (Settings is off until a Settings window exists). It reads clearly against the night sky. The dummy count updates live
  ("Strike the training dummy 2/3").
- **The beam:** worn **bone-coloured chevrons** scrolling from you to the target, over an ember glow, with an ember
  ring on the floor at the target. No navy, blue or black outlines, no cartoon yellow.
- **The marker:** a bouncing ember **broadhead arrowhead** over the target ("HERE"), not blue.
- **Targets:** the nearest training dummy; then the **Smith or Apothecary, never the Inn**; then the crypt gate.
- **In the crypt:** the beam is gone. `tutorial me` there is refused with "You can't restart the tutorial inside a
  dungeon".
- **Finish:** once you're home from the crypt, exactly **one** toast: "Tutorial complete: **+50 gold**". Gold goes up
  by 50, and the line and beam are gone.
- **Skip:** the line and beam vanish and you get no gold.

**Shots:** `02_step_line.png`, `02_beam_to_dummy.png`, `02_marker_close.png`, `02_beam_to_gate.png`, `02_complete_toast.png`

- [ ] The STEP line is readable and clear of the top bar
- [ ] The chevrons read as bone and the marker as ember, with no blue or navy outlines
- [ ] The beam goes dummy, then Smith/Apothecary (not the Inn), then gate, and hides inside the run
- [ ] The finish pays +50 with one toast; skip pays nothing; restart is refused in a run

## 3. Training dummy: every class's moves, first and third person

The dummy is in `Workspace.Training`, near (8, 6, 34). Use `outfit <Class>` (or the Class window) to switch
classes. Do every row in **first person**, then press **V** and do it again in **third person**. Then do the attacks
once more **while walking**.

| Class | Do | Correct |
|---|---|---|
| Ironbound | 3 left clicks in a row | rising cut, lunging horizontal, heavy crouching 3rd blow; the blade lands when the hit number shows |
| Ironbound | hold right click | the guard pose holds for as long as you hold |
| Wizard | left click | left-palm bolt thrust, with the staff kept in the right hand |
| Wizard | right click | crouching nova slam and its ring |
| Rogue | 4 left clicks | stab, off-hand jab, slash, heavy 4th |
| Rogue | right click | shoulder-first dash, legs moving |

**Correct in every row:**
- The dummy flinches, and each hit has a sound and a spark burst.
- The blade cuts **edge first**, not with the flat.
- While walking, the legs keep walking while the arms attack.
- **No blade passes through your own body** (the real meshes were never seen animating).
- At rest, the sword and daggers sit naturally in the hand (the grip was rolled a quarter turn).

**Shots:**
- `03_ironbound_swing3_1p.png` and `03_ironbound_swing3_3p.png`
- `03_block_3p.png`, `03_wizard_nova_3p.png`, `03_rogue_dash_3p.png`
- `03_grip_rest_1p.png` and `03_grip_rest_3p.png`
- If a blade clips anything, the clip's name and a shot

- [ ] Ironbound: 3-hit chain plus held block, in 1st and 3rd person
- [ ] Wizard: bolt plus nova, in 1st and 3rd person
- [ ] Rogue: 4-hit chain plus dash, in 1st and 3rd person
- [ ] Walking attacks keep the legs walking; no blade clipping; the resting grip looks right

## 4. Smith: buy, sell, upgrade

Run `givecash me 500` if you're short. Walk to Brann the Smith and press **E** (Talk).

1. **Buy** a Common piece.
2. **Sell** a piece from the bag.
3. **Upgrade** a Common piece you're **wearing** to Fine.

**Correct:**
- The keeper stands behind the counter on the floor (not floating) and waves as you walk up.
- The window shows tier-coloured names, with prices in green when you can afford them and red when you can't.
- Gold changes by **exactly** the listed price each time.
- The upgraded worn piece stays equipped in its slot.
- Walking away closes the window.

**Shots:** `04_smith_window.png`, `04_smith_keeper.png`

- [ ] Buy, sell and upgrade each move gold by the exact price, and the worn piece stays equipped

## 5. Apothecary draught

1. Talk to Mother Wren.
2. Buy one Health Draught (25 gold).
3. Take some damage: the dummy's counter, or a crypt enemy.
4. Press **Z**.
5. Press Z again at full health.

**Correct:**
- The draught shows on the hotbar as "Z x1".
- Drinking it fills health (+60) and the count goes to 0 (dimmed).
- At full health the drink is refused and **nothing is used up**.

**Shots:** `05_hotbar.png`

- [ ] The draught can be bought, heals, the count drops, and it is refused at full health

## 6. Inn rest

1. Take damage.
2. Talk to Old Gideon in the Gilded Raven.
3. Rest.
4. Rest again at full health.

**Correct:**
- The first rest fills health and mana for **10 gold**.
- The second rest is refused and charges nothing.

- [ ] Rest heals for 10 gold, and is refused free of charge when you're full

## 7. Tavern: windows and interior

Walk into the Gilded Raven, through the door, round the hall and up the stairs. Look at the windows from inside
and outside, moving the camera slowly.

**Correct:**
- **Windows:** the glass doesn't flicker or shimmer (no z-fighting) at any angle.
- **Interior:** warm, darker plaster and wood, matching the Blender renders, **not white**.
- **Furniture:** the card table and 4 stools stand mid-hall, not sunk into the bard stage.
- **Footsteps:** wood steps inside.
- **Floor:** no green ground poking through the planks.

**Shots:** `07_tavern_window_outside.png`, `07_tavern_window_inside.png`, `07_tavern_hall.png`

- [ ] No window flicker from any angle
- [ ] The interior colour is right (not white), and there's no ground through the floor

## 8. Village buildings and ground

Walk past the smithy, apothecary (go inside and open its door), chapel (door, aisle, graveyard), the houses, the well
and the notice board. Then look across the ground around the tavern and up at the north peak.

**Correct:**
- Every building is textured and sits on the ground, with no gaps.
- You can walk through the open doors.
- Warm lights are on at the houses, chapel and well.
- The ground around the tavern shows **grass**, with no **lavender strip**.
- The **north peak** is textured, not flat-coloured.

**Shots:** `08_village_wide.png`, `08_chapel.png`, `08_ground_by_tavern.png`, `08_north_peak.png`

- [ ] All 9 buildings look right and the open ones are walkable
- [ ] Grass by the tavern and a textured north peak (no lavender strip)

## 9. Gate to Sunken Crypt: solo

Walk into the gate at the village's west edge (GateArrival is about (-134.5, 10.6, 120)).

**Correct:**
- A "Descending in N" countdown, then you land at the stair foot of a crypt.
- The first two rooms are quiet. Enemies (ghouls, bone archers, wraiths) idle, chase, wind up, hit and die above the
  floor, and drop gold piles or satchels.
- The beam is hidden.
- Leaving through **Climb out** at the stair top sends you back to the gate.

**Shots:** `09_crypt_arrival.png`, `09_crypt_fight.png`

- [ ] A solo run builds, the enemies fight properly, and Climb out works

## 10. Gate to Sunken Crypt: 2 players

Two clients, either in the same Roblox party or as two public players walking in within 5 s of each other.

**Correct:**
- Both players land in **one** run, side by side.
- Each player's **PARTY** panel (left edge) lists the other, with a class icon and a health bar that follows the
  damage taken.
- A second run gets a different layout.

**Shots:** `10_party_panel.png`

- [ ] Both land together, and the party panel shows and tracks the other player

## 11. Boss, results and gold count-up

Clear to the Sanctum and kill The Sexton (the crypt boss).

**Correct:**
- The boss banner shows on entering the Sanctum.
- After the kill: the **CRYPT CLEARED** banner, then the Results window with GOLD / LOOT / SLAIN / TIME cards.
- The HUD gold **counts up** to the new total (it doesn't jump).
- After 8 s you're back at the gate.

**Shots:** `11_results.png`, `11_gold_countup.png`

- [ ] The banner, the Results cards, the animated gold count-up, and the return home

## 12. Loot pickup and Gear window

1. In a run, walk over a gold pile and a satchel.
2. Press **G**.
3. Equip a chest piece and a weapon.

**Correct:**
- The drops bob, and walking within ~6 studs picks them up.
- The item lands in the Gear window's bag with its tier colour.
- Equipping raises max health or damage: the health bar's max goes up and the dummy's numbers rise.
- The equipped piece shows on your character.

**Shots:** `12_gear_window.png`

- [ ] Pickup works and equip changes your stats

## 13. Vitals HUD chip

1. Take a hit from the dummy or an enemy.
2. As Wizard, spend mana.

**Correct:**
- The health bar drops and a pale **chip** holds for about 0.35 s, then **slides** down.
- The mana and stamina bars move.
- Ironbound and Rogue show no mana bar.

- [ ] The chip holds, then slides; the bars track

## 14. Drowned Ossuary unlock

1. With the **new-player** save before its first crypt clear, find the **Descend deeper** pad on the south side of
   the gate arch.
2. Clear the crypt once.
3. Use the pad again.

**Correct:**
- Before the clear, the pad is locked.
- The first clear toasts "Drowned Ossuary unlocked", and the pad then starts an Ossuary run.
- **Enemies:** drowned thralls, crawlers and archers. The **Bellwarden** slams where its clapper lands.
- Clearing it shows "OSSUARY CLEARED" and gives gold plus a Cursed piece.

**Shots:** `14_ossuary.png`, `14_bellwarden.png`

- [ ] Locked before a crypt clear and open after it; an Ossuary run plays and clears

## 15. Rejoin persistence

Stop and start the playtest (or leave and rejoin).

**Correct:**
- Class, gold, bag, equipped gear and dungeon clears are all unchanged.
- A finished tutorial doesn't come back. One stopped part-way resumes at its step.

- [ ] Everything saved comes back exactly

## 16. Phone layout (Device Simulator)

Choose iPhone 13, landscape (and one small Android phone if there's time). Replay stops 1, 2, 3, 4, 11 and 12
briefly.

**Correct:**
- Nothing overlaps:
  - The STEP line and SKIP sit under the top bar.
  - SKIP is clear of STRIKE.
  - The party panel stays clear of the thumbstick.
- All windows fit and their buttons can be tapped.
- STRIKE / SKILL attack, the potion squares can be tapped, and the Talk prompt can be tapped.

**Shots:** `16_phone_hud.png`, `16_phone_tutorial.png`, `16_phone_shop.png`, `16_phone_results.png`

- [ ] No overlap; every button can be tapped; you can fight, shop and drink on the phone

## 17. Audio by ear

Play with sound on, at a normal volume.

**Correct:**
- **Village:** crickets and wind, with an occasional owl, raven or gust.
- **Tavern:** crowd and fire. Going in and out fades over about 2.5 s, with no hard cut.
- **Crypt:** a low rumble, choir, drips and chains.
- **Footsteps:** wood inside, stone on the streets.
- **Combat:** every swing, spell, hit and death has a sound.
- **Levels:** no sound is painfully louder than the rest, and the ambience doesn't bury the combat.
- Note any sound that's weak or wrong, with where you heard it. The footstep takes are the known weakest.

- [ ] The levels sit right and the fades are smooth
- [ ] The footstep sounds are acceptable (or list what to swap)

## 18. Class outfits on the player

For each class (`outfit Ironbound`, then `outfit Wizard`, then `outfit Rogue`): stand in third person, walk, run, jump and
turn. Then switch to first person and look at your hands.

**Correct:**
- The armour is **textured** on all three: the Wizard isn't grey (if it is, see "Before you start").
- Every piece stays on its body part while walking and jumping.
- In first person, the **gauntlets / sleeves** are drawn on your arms and nothing blocks the view.
- **Known look issues to judge:**
  - the Roblox face showing inside the Wizard / Rogue hoods (a hood-shadow fix is with Forge);
  - skin or the player's own pants showing between plates (an under-suit fix is with Claude Code).
  Note whether each fix is in and whether it reads right.

**Shots:** `18_ironbound_3p.png`, `18_wizard_3p.png`, `18_rogue_3p.png`, `18_<class>_1p_hands.png`, `18_jump.png`

- [ ] All three sets are textured and stay on while walking and jumping
- [ ] The first-person gauntlets show and look right
- [ ] The hood faces and plate gaps are acceptable (or listed)

---

## Sign-off

- [ ] Every box above is ticked, or its failure is listed below with a shot
- [ ] No red script errors in the Output for the whole pass
- [ ] Chandler accepts the class outfits' look (plan item 1)
- [ ] Chandler publishes. Version published: `v____`, date `________`

**Failures / notes:**

-
