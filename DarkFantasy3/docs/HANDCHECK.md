# Dark Fantasy 3 — 10-minute pre-publish hand check

Use the release candidate and two disposable test profiles. Allow ~6 minutes for the Crypt and ~4 for listening and rejoining; finish any unchecked boss steps even if the run takes longer. For the full pass see [PLAYTEST.md](PLAYTEST.md). Record the place version and any failed step with the client and symptom.

## 1. Two-player run (about 6 minutes)

- [ ] In Studio choose **Test → Clients and Servers**, set **2 players**, and start — two clients join the same village server.
- [ ] Pick Ironbound on A and Wizard on B; use the Party panel to invite B from A and accept — both panels list the same two members.
- [ ] Record each client's starting gold, then walk A through the Sunken Crypt gate and B through within **5 seconds** — both land in the same run and see each other in the entry room.
- [ ] Compare a regular enemy and the Sexton to their solo max HP for the same enemy type (use the server view if the HUD doesn't show numbers) — about **1.25×** and **1.60×**, respectively; enemy counts alone don't prove scaling.
- [ ] Defeat **The Sexton of the Sunken Crypt** together — both see **CRYPT CLEARED**, then Results after the banner finishes; both receive gold and a Fine gear piece.
- [ ] Wait about **10 seconds** after the kill — both return to the village gate forecourt, with rewards visible in Gear (**G**).
- [ ] Check **Descend deeper** at the gate — it admits the party to the **Drowned Ossuary** after the Crypt clear; on fresh profiles it should have been locked before the clear.

## 2. Listen and check Settings (about 4 minutes; start during the run)

- [ ] Listen outdoors in the village — crickets and wind sit under the mix; don't wait for an occasional owl or wolf to tick this off.
- [ ] Walk into and out of the **Gilded Raven** — room murmur and fire replace the outdoor bed and fade back on exit, without a hard cut.
- [ ] Walk on village dirt/grass, tavern wood planks and Crypt stone — steps change from soft ground to hollow wood to hard stone, without doubling.
- [ ] Listen just inside the **Sunken Crypt** — rumble, choir and occasional drips replace village ambience; combat stays clear over them.
- [ ] Land an Ironbound sword hit, Wizard staff hit and spell, and Rogue dagger hit (use the village dummy for whichever class you're missing) — steel, magic and quick dagger impacts are distinct, audible and not clipping.
- [ ] Listen during the Sexton fight and at the kill — boss cues cut through the mix without burying player hits or turning the clear into a volume spike.
- [ ] Enter the **Drowned Ossuary** and listen — the configured Crypt bed is shared by dungeon runs; no village bleed or doubled beds. Hear the **Bellwarden** windup and clapper slam in the boss room — the growl warns before the impact, and the slam reads clearly. Don't mark the boss check if you only reached the entrance.
- [ ] On A set **Music OFF, Sounds 100%**; on B set **Music 100%, Sounds OFF** — only the intended layer mutes on each client; footsteps and hits still play on A, music still plays on B.
- [ ] Stop and relaunch the two-client test with the same profile identities and persistence enabled for the test environment — each client restores its own camera choice (set different choices before stopping) and audio values. If local test saves don't persist, repeat in an access-controlled test place; don't count a same-session reopen as a save check.
