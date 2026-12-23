# Drop A Safe: design

## Why this idea

Based on Roblox's Most Popular row and guides to those games, December 2026.

| Popular game | What works | How it is used here |
|---|---|---|
| Steal An Egg, Steal a Brainrot | Mystery item, carry it home, passive income, other players can take it from your base (never on the way there) | Loot on pedestals, stealing with a 2.5 s hold, base lock, Frying Pan |
| Throw An Egg Into Space | One silly verb; distance equals luck | Drop height equals luck, tower floors as progression |
| Real Plane Damage, Voxel Wars | Watching things break | Safes smash, cars and stalls get wrecked for bonus cash |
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
6. Buy floors, strength, pedestals and better safes. Rebirth for +50% income.

Side action: rob Grandpa's Garage (an NPC base, so stealing works in an empty server), rob players, catch airdrops.

## Numbers

Tuned with `node tools/simulate.js`, which reads the Config files and plays hundreds of pretend players. For the median one: first smash 0:38, floor 2 at 4:04, Gold Safe 7:02, floor 3 at 8:05, first rebirth 13:28, and rebirths 2 to 4 at 29, 49 and 72 min. Real players have not confirmed any of it. The simulator ignores players robbing each other.

Safes are paid for on every drop. After the first few minutes permanent upgrades come about 3 minutes apart, so a fourth upgrade (such as + income) would help.

## Not done yet, in suggested order

1. Play with real people over the internet. Two simulated players already pass every stealing, pan, flattening, lock and loot ownership check (`node tools/studio.js two`), but without real lag.
2. Compare real play times with the simulator and adjust prices.
3. Try the new map on a phone. Loot, safes and the map are all Blender models now, and the map draws about twice as many calls as the old one (60 fps on a PC). The menus were checked on simulated iPhones and an iPad, but speed and touch need a real phone.
4. Publish privately with max players set to 6 (there are 6 player bases), then test saving and quick rejoins. Saving and the leaderboard survive a rejoin in Studio; two servers fighting over one save is untested.
5. Collection book and mutations (gold, rainbow) for long-term goals.
6. Game passes and codes.
7. Icon and thumbnails are made (`assets/store`) but not uploaded. `docs/PUBLISHING.md` has the steps to go public.
