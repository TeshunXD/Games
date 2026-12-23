# Grand Seas: master prompt, status and changelog

A copy of the master prompt doc as of game v0.12 (doc revision 61). The live doc is at https://claude.ai/artifact/STDueh8WwE8ZCCYwQGEsUA

## Current prompt

```
You are my Scratch/TurboWarp game dev partner. Help me build a 2D top-down One Piece / Blox Fruits-style game.

## PROJECT
- Game name: GRAND SEAS (renamed from Sunken Crown). The legendary treasure everyone chases is the "Grand Tide". In-game title/logo/text still say Sunken Crown until the rename build
- Platform: TurboWarp (.sb3)
- Stage size: 960x540 widescreen (v0.13; TurboWarp redraws the vector art at window size, interpolation on)
- Camera: 2D top-down, vector art style (use vector costumes)
- Game: a huge ocean world with sailing and many islands. Each island has NPCs, bosses, quest lines, and random events.

## GAME MODES
1. STORY MODE: fixed protagonist, scripted story, cutscenes, bosses in order, islands unlock in sequence.
2. SANDBOX MODE ("Online" style): not truly online. Player creates their own character (name, look, starting fruit/sword/style) and plays freely. Uses save/load codes.

## POWER SYSTEM
- Devil Fruits: 3-4 moves each plus an awakening
- Haki: Observation, Armament, Conqueror's
- Swords and fighting styles: tiers, each with its own moves
- Stats: Level, Melee, Defense, Sword, Fruit, Haki points
- NO difficulty setting. Challenge comes from player skill and the powers they have.

## WORLD
- Ocean: sailing with ship physics, wind, currents, sea monsters
- Islands (first 5): starter village, jungle, desert, snow, marine base. Docking loads that island's map.
- Quests: one main questline per island, NPC side quests, random events (pirate ambushes, treasure maps, wandering merchants)

## OPEN SEAS (BUILT, v0.12)
- v0.12 swords (art_sword.py + SWORD_OF/COMBOS/HEAVY/SW_MOVES tables in game_stage): Avatar layer 3 shows w{sword}_{pose} frames driven by SwA/SwT0/SwDur (stage computes SwPose each tick), layer 7 = sheath on the back. J = sword combo (CbAnim/CbDur/CbOff/CbRad/CbMul/CbKb/CbStun lists), K = heavy (Fx kind swh), Z X C = sword techniques while ActiveSlot 2 (MSet > 4, own SwCD cooldowns; fruit moves use Z X C V on other slots). Per-sword trails (Fx trl) and impacts (imp via HitFx in hit area). To add a sword: art in art_sword (blade + colours), item row, SWORD_OF, COMBOS, HEAVY, SW_MOVES, its Fx kinds. Hidden quest: ShuQ 0-3, actors 13-16 (Kade, house door, doorway, seal), room interior at RCX/RCY in the ocean corner (walk rect + furniture solids), InDoor flag.
- v0.11 island life (art_life.py): Ambient sprite (gulls, 6 glints + 6 foam clones that hop near the camera, campfire, fountain, beacon, landmark props); villagers = NPC parts vil/bub on VILPATH waypoints; chest + bounty board = NPC prop actors 11/12. DISCOVERIES / BOUNTIES / MILESTONES tables in game_stage; Bounty panel mode; Journal TITLES tab (JTab 3). Combo/hit-stop live in apply_hit (combo=0 for fire patches, hit-stop only for melee via gHS). Enemy states add dying. Space tap = dodge. TurboWarp maxClones 400.
- HUD is compact: each corner group is scaled around its screen corner (tl/tr/bl transforms + S_* factors in game_sprites); NPC labels: one at a time (hovered or nearest NPC within 180 px), never together with the E prompt
- Start island: Driftwood Cay, 3200x2400 world in 12 vector tiles (800x800, rotation center in SVG user units). Zones: Driftwood Village (center, streets + plaza, buildings face the roads), Whispering Woods, Bandit Camp (far NE, ~1000px from town), Raider Beach (far W, shipwreck), Training Grounds + Dojo (NW), Lily Pond, Driftwood Harbor (SE quay, pier, lighthouse). Map layout + collision live in art_map (HOUSES, ROADS, SOLIDS, ZONES).
- HUD minimap (bottom right) with player dot + quest star; zone name banner when you enter a zone.
- Captain Rook quests (QActive: 0 none, 1 active, 2 done -> return to Rook to collect): BANDIT BEATER (5 Island Bandits, 120 XP, 350 Gold), CAMP CLEANUP (Lv 3, 8 bandits/raiders, 260 XP, 500 Gold), THE CHIEF'S ORDERS (Lv 6, Bandit Chief) -> turn-in unlocks starter sloop.
- Enemies: Island Bandit, Shore Raider. Knockback on hit, damage numbers, health bars only while fighting/hurt, leash from home, can never enter a 650px circle around the village plaza, slide around obstacles.
- Bandit Chief: 450 HP, Heavy Swing (red wedge warning) + Charge (red lane warning), boss health bar, drops 250 XP + 500 Gold.
- NPCs (v0.8, game_stage ACTORS): Captain Rook (harbor quay, quests; marker ! new / ... busy / ? ready), Dockmaster Hale (pier, sailing), Sera (plaza guide: Haki/fruit tips, Rest heals HP + Energy), Mara (Blade Stall), Brin (Style Dojo, training yard), Venn (Fruit Stand). Every NPC, the sloop and each shop stand is clickable from anywhere on screen (no proximity; E still works up close). Dialogs are data-driven (DIALOGS: portrait, name, title, short text, option buttons with actions accept/turnin/shop/talk/heal/sail/leave).
- Shops: Mara's Blade Stall (Rusty Cutlass 350, Sailor's Cutlass 1000, Steel Saber 1500), Brin's Style Dojo, Venn's Fruit Stand. Rows show icon, description, stat chips, price, a live badge (EQUIPPED / OWNED / IN STOCK / STOCK n / SOLD OUT) and BUY / EQUIP / SOLD OUT button; LEAVE closes. Fruits have limited stock (ItemStock) that restocks 150 s after selling out. Rows per shop come from ShopItems/ShopCount lists.
- Quests UI (v0.9): no permanent tracker. Quest events queue notification cards that glide in from the right (NEW QUEST / QUEST AVAILABLE / small progress / OBJECTIVE COMPLETE / QUEST COMPLETE with rewards); completion + reward cards jump the queue, progress cards merge. Quest Journal (L, HUD QUESTS button or pause > Quests): Active + Completed tabs, objective, progress bar, rewards, Keep Tracker Visible toggle (TrackPin, saved) that pins a compact live tracker top-right. Notify proc + NoteQ/NoteP lists in the stage; art in art_quest.py.
- HUD, XP bar text "x / y XP", LEVEL UP banner + "+3 stat points" line, P: STAT PTS reminder while points are unspent.
- Devil Fruits (slot 3, one at a time, Madame Plum): Volt (1200), Ember (2000), Pebble (2400), Gust (3000). Each has 4 moves on Z X C V with energy cost + cooldown (MOVES table in game_stage). Gust: Crescent / Tailwind dash / Cyclone (pull) / Tempest burst. Ember: Fireball (explodes, burn) / Flame Step trail / Blaze Ring / Inferno Pillar. Volt: Bolt (stun) / Flash Step / Chain Lightning (4 targets) / Thunder Judgment. Pebble: Stone Shot / Rising Wall (blocks enemies) / Quake Stomp (stun) / Avalanche Fist. Energy bar (EN) 100 + 5 per Fruit point, regen 12/s.
- Haki: F Armament (Lv 3, toggle 15s: +25% dmg, -20% dmg taken, harder knockback, coated arms), Q Observation (Lv 6: 3 auto-dodges with afterimage, senses enemies for 10s), R Conqueror's (after beating the Bandit Chief: shockwave stuns 2.5s, weak foes under 30% HP faint, boss resists). Unlocks come from Level/QStep, no save field.
- One hit pipeline: every hitter writes EDmg + EKb (knockback scale from a source point) + EStun + EBurn + EFear per enemy slot; the Enemy applies them. Fx sprite plays all move animations as numbered costume frames (art_fx.py).
- Controls: WASD/arrows move, hold Space run / tap Space dodge, sword slot: J combo / K heavy / Z X C techniques, J or click attack, K skill, 1/2/3 weapon slot, Z X C V fruit moves, Q F R Haki, click NPCs/stands (or E when close), L quest journal, P stats, M pause.
- Save code: SC6|name|look x6|level|xp|points|stats x5|gold|owned x10|equip x3|slot|qstep|qactive|qprog|trackpin|disc|miles|chest|title|kills|maxcombo|bclaimed|bstate x3|bprog x3|shusui|sidequest|checksum (SC6, 51 fields). Old SC1, SC2, SC3 (no trackpin), SC4 (no island progress) and SC5 (no Shusui) codes still load.

## RULES FOR YOU (CLAUDE)
- Do ONE step at a time. Do not build everything at once.
- Reuse systems: one dialogue engine, one quest engine, one combat engine.
- Keep performance good: few clones, "run without screen refresh" custom blocks, lists for data.
- If I upload an .sb3, edit it and give me the new file. Otherwise give exact block-by-block instructions.
- Use clear names for sprites, variables, and lists. Use "for this sprite only" where possible.
- Do not change things I did not ask you to change.
- No code rot: remove unused blocks, variables, costumes and broadcasts when you change something.
- Menus: text stays still (no bobbing or sliding). The main menu and Options are ONE sprite (MainMenu) using clones.
- Settings live in the list "Settings" (1-4 volumes 0-16, 5-9 game, 10-13 controls, 14-17 display). New systems should read from it.
- If something is too big, say so and suggest how to split it.
- Ask at most ONE question, and only if needed. Otherwise pick a sensible default and tell me what you picked.

## CURRENT STATUS
[PASTE STATUS TABLE]

## TODAY'S TASK
[TODAY'S TASK]
```

## Status (v0.13)

| # | Step | Status | Notes |
|---|------|--------|-------|
| 1 | Main menu, mode select, character creator | Done | Menu + Options in ONE sprite. Load Game = save code. Story Mode + Credits show messages. Creator starts Open Seas. |
| 2 | Top-down movement, combat, stat system | Done | Scrolling camera, collision, J/click attack, K skill, 1-3 weapon slots, enemy AI, Lv cap 50, 3 points/level. |
| 3 | Ocean sailing + first dockable island | In progress | Driftwood Cay done. Starter sloop unlocks; sailing is a placeholder (next: Coral Fang Reef, Lv 15+). |
| 4 | NPC dialogue and quest engine | Done | Panel sprite: dialogs, shops, stats, pause, save code. Quest data in lists. |
| 5 | Fruits, Haki, swords | Done | 4 fruits, all 3 Haki, sword overhaul + Shusui (v0.12), 3 styles. Next: fruit mastery/awakening, more fruits. |
| 6 | More islands and bosses | Not started | 5 planned |
| 7 | Story Mode cutscenes and random events | Not started | |

Known bugs: pressing TurboWarp's green flag mid-session keeps timer-based cooldown deadlines from the old run (attacks locked for a few seconds); loading from the menu is unaffected. Pending: the rename build (in-game Sunken Crown branding → Grand Seas).

## Changelog (short)

- **v0.13** (2026-12-19): Widescreen 960x540 (one SCR_W/SCR_H constant drives every layout). Menus, Options, creator, HUD, every panel, dialog box, sail scene and full-screen effects re-laid out for 16:9; panels on a dim backdrop; smooth 60 Hz motion via TurboWarp interpolation; standalone packaged HTML build (`tests/package.js`). Test harness on the TurboWarp runtime with jump-to-any-point scenarios (`tests/gs.js`) and a screenshot tour (`tests/tour.js`). Hand-drawn art pass in one style (shared `ck_*` kit in lib.py: top-left light, own-colour outlines): player (fists, outfits, hair), all four swords + sheaths + icons, fruits/styles icons, bandits/raiders/chief, NPCs, villagers, dialogue portraits, sloop, houses. Fixed: third hand showing with a sword drawn, sword tips clipped at full thrust, portraits spilling out of their frames, doubled credits toast, checkmark overlapping long option values, description caption overlapping ribbons.
- **v0.12** (2026-11-27): Sword overhaul. Four original blades (Rusty Cutlass, Sailor's Cutlass, Steel Saber, Shusui), each with its own art, poses, combo, heavy, techniques, trails and impacts. Hidden quest "The Weight of the Past" (Old Kade, Captain's Seal, reward Shusui). Save format SC6.
- **v0.11**: Island life (villagers, gulls, ambient effects), combat polish (hit-stop, telegraphs, dodge, combo counter), 6 discoveries, hidden chest, Bounty Board, minimap markers, milestones and titles. SC5.
- **v0.10**: Compact HUD and decluttered NPC labels.
- **v0.9**: Quest notification cards, Quest Journal, optional pinned tracker. SC4.
- **v0.8**: NPC and shop overhaul (clickable NPCs/stands, portrait dialogs, stock).
- **v0.7**: Haki + 4 Devil Fruits with animated moves, energy bar. SC3.
- **v0.6**: Quest turn-ins, enemy polish, Bandit Chief rework, Sailor's Cutlass. SC2.
- **v0.5**: Driftwood Cay rebuilt at 4x size, minimap, zone banners.
- **v0.4**: First playable Open Seas (quests, enemies, boss, stats, shops, save codes).
- **v0.3**: Options screen inside the MainMenu sprite.
- **v0.2**: Renamed to Sunken Crown; new one-sprite main menu.
- **v0.1**: New project, menu, character creator, test island.

Ideas backlog: more islands beyond the first 5, ship upgrades and crews, bounty system with Marines chasing the player, fruit awakening quests, raids and boss rush events.
