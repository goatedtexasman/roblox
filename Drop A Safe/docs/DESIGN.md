# Drop A Safe: design

## Why this idea

Based on Roblox's Most Popular row and guides to those games, December 2026.

| Popular game | What works | How it is used here |
|---|---|---|
| Steal An Egg, Steal a Brainrot | Mystery item, carry it home, passive income, other players can take it from your base (never on the way there) | Loot on pedestals, stealing with a 2.5 s hold, base lock, Frying Pan |
| Throw An Egg Into Space | One silly verb; distance equals luck | Drop height equals luck, tower floors as progression |
| Real Plane Damage, Voxel Wars | Watching things break | Safes smash, and cars and stalls glow gold while you aim and pay cash when hit |
| DON'T TRUST YOUR FRIENDS | Players are the danger | A falling safe flattens whoever is under it and makes them drop their loot |

The twist: the drop that makes you lucky also puts your loot far below you, next to everyone else. You get 6 seconds alone with it, counted from the end of the drop cutscene. Higher is luckier but takes longer to climb.

Searching for "Drop A Safe" and close names found no game with this loop. The nearest was Break and Steal, where you open safes at pedestals. Search Roblox itself before settling on the name.

Roblox says its recommendations look at engagement, retention and monetization (create.roblox.com/docs/discovery). So the first smash should come within a minute, and there should always be a next floor or safe in reach.

## Loop

1. Take a safe from the yard. Rusty is free.
2. Ride the lifts. Each floor must be unlocked.
3. Face over the edge and drop. A cutscene follows the safe down and rolls through the rarities. Luck = safe luck x (1 + fall / 60) x Lucky Minute.
4. Jump down and grab the loot. There is no fall damage.
5. Bring it home. It pays every second.
6. Spend it in the upgrade tree and on better safes. Rebirth for +50% income: it resets the tree, except abilities.

Side action: rob Grandpa's Garage (an NPC base, so stealing works in an empty server), rob players, catch airdrops.

## Numbers

Tuned with `node tools/simulate.js`, which reads the Config files and plays hundreds of pretend players. For the median one: first smash 0:36, floor 2 at 4:13, floor 3 at 8:05, Gold Safe 8:07, first rebirth 13:13, and rebirths 2 to 4 at 28, 44 and 62 min. Real players have not confirmed any of it. The simulator ignores players robbing each other.

Safes are paid for on every drop. The longest wait for an upgrade in the first hour is about 2 and a half minutes.

## Upgrade tree

A honeycomb like the one in Grow Wings: a safe in the middle and six coloured branches. Buying a hexagon opens the ones after it.

| Branch | Gives | Ability on it (bought once, kept through rebirths) |
|---|---|---|
| Up: tower | Floors 2 to 7 | Express Lift: the ground lift goes to your best floor |
| Up right: luck | +10% luck a level, 8 levels | Double Drop: 15% chance of a second item |
| Down right: money | +10% income a level, 10 levels | |
| Down: base | Pedestals 5 to 10 | Zip Home: teleport to your base every 90 s, not with a safe or stolen loot |
| Down left: speed | +4% speed a level (6), +1 s of sprint a level (6) | Second Wind: dropping a safe refills stamina |
| Up left: strength | Haul safes faster, 15 levels | |

Everyone can sprint from the start: 1.45x speed for 3 seconds, refilled at 0.4 s per second.

## Game passes

| Pass | Gives | Why it is fair |
|---|---|---|
| 2x Cash | Double income, sales and wreckage cash | Faster, not stronger. Loot can still be robbed. |
| 2x Luck | Double luck on every safe you drop | Every item can still drop for everyone. Airdrops ignore it. |
| VIP | Gold pan and base sign, [VIP] in chat, 2x cash while away | Looks, plus something that only counts when not playing |

The vault (`Config/Vault`) is the cheap way in, after Grow a Garden's Forever Pack: nine boxes opened in order, free then 7 to 99 Robux, for minutes of 2x cash and pan looks. Unlike that one it ends, shows every reward and price up front, and has no timer.

Permanent passes, not timed boosts: one price, nothing to run out, and no pressure to keep buying. Simulated first rebirth: 13:13 without passes, 9:38 with cash, 11:00 with luck, 8:08 with both. Run `node tools/simulate.js --quick --cash 2 --luck 2` after changing one.

## Pets

For new players who want a shorter grind, and worth having for good. Known pets, never random ones, and one out at a time. Every boost is a share of what the player already has, because the owner doesn't want pets that fade. None adds luck, hands out cash at once, or speeds up robbing.

Developer products, bought once and saved with the player. Paying again for one you own gives 30 minutes of 2x cash.

| Pet | Price | Gives |
|---|---|---|
| Gym Hamster | 49 | 50% faster hauling safes, 20% faster empty-handed |
| Getaway Raccoon | 79 | 60% faster carrying your own loot. Not stolen loot |
| Guard Bulldog | 79 | Base lock 90 s instead of 45, thieves hold 5 s instead of 2.5. The 30 s between locks stays |
| Piggy Banker | 99 | 25% more cash per second, after rebirths and passes, and at least $40. Not while away |

No speed goes past `Game.TopSpeed`. Simulated with the pet from the first second, time saved at the first and the sixth rebirth: pig 16% and 13%, raccoon 5% and 4%, hamster 5% and 4%. The first rebirth takes 10:59 with the pig and 13:04 without a pet. The simulator has no thieves among players, so it says nothing about the bulldog.

## Free rewards

The CODES tab has everything that costs nothing. All of it is worth little on purpose: a new player who uses all six codes and came through an invite has $2,000 to start with, and their simulated first rebirth is 12:50 instead of 13:13.

- Promo codes (`src/server/Codes`): $250 each, once per player.
- Friends (`Config/Friends`): 5 minutes of 2x cash for each friend who is new to the game and stays a minute, 5 friends at most. The friend starts with $500. After Legendary or better loot a sign offers to invite someone.
- Update alerts: asks permission only. Nothing sends an alert yet.

## Not done yet, in suggested order

1. Play with real people over the internet. Two simulated players already pass every stealing, pan, flattening, lock and loot ownership check (`node tools/studio.js two`), but without real lag.
2. Compare real play times with the simulator and adjust prices.
3. Try the new map on a phone. Loot, safes and the map are all Blender models now, and the map draws about twice as many calls as the old one (60 fps on a PC). The menus were checked on simulated iPhones and an iPad, but speed and touch need a real phone.
4. Publish privately with max players set to 6 (there are 6 player bases), then test saving and quick rejoins. Saving and the leaderboard survive a rejoin in Studio; two servers fighting over one save is untested.
5. Collection book and mutations (gold, rainbow) for long-term goals.
6. The game passes are built and wait for their ids (`docs/PUBLISHING.md`).
7. Icon and thumbnails are made (`assets/store`) but not uploaded. `docs/PUBLISHING.md` has the steps to go public.
