# Drop A Safe: design

## Why this idea

Based on Roblox's Most Popular row and guides to those games, December 2026.

| Popular game | What works | How it is used here |
|---|---|---|
| Steal An Egg, Steal a Brainrot | Mystery item, carry it home, passive income, other players can take it | Loot on pedestals, stealing with a 2.5 s hold, base lock, Frying Pan |
| Throw An Egg Into Space | One silly verb; distance equals luck | Drop height equals luck, tower floors as progression |
| Real Plane Damage, Voxel Wars | Watching things break | Safes smash, cars and stalls get wrecked for bonus cash |
| DON'T TRUST YOUR FRIENDS | Players are the danger | A falling safe flattens whoever is under it and makes them drop their loot |

The twist: the drop that makes you lucky also puts your loot far below you, next to everyone else. You get 6 seconds alone with it. Higher is luckier but takes longer to climb.

Searching for "Drop A Safe" and close names found no game with this loop. The nearest was Break and Steal, where you open safes at pedestals. Search Roblox itself before settling on the name.

Roblox says its recommendations look at engagement, retention and monetization (create.roblox.com/docs/discovery). So the first smash should come within a minute, and there should always be a next floor or safe in reach.

## Loop

1. Take a safe from the yard. Rusty is free.
2. Ride the lifts. Each floor must be unlocked.
3. Face over the edge and drop. Luck = safe luck x (1 + fall / 60) x Lucky Minute.
4. Jump down and grab the loot. There is no fall damage.
5. Bring it home. It pays every second.
6. Buy floors, strength, pedestals and better safes. Rebirth for +50% income.

Side action: rob Grandpa's Garage (an NPC base, so stealing works in an empty server), rob players, catch airdrops.

## First-pass numbers

All prices, odds and incomes are guesses that have only been tested by one player in Studio. Average income per drop is pulled up by rare items: at floor 1 with a Rusty Safe the average is about $24/s, but 84% of drops are Common or Uncommon and pay $1 to $8/s.

## Not done yet, in suggested order

1. Test with 2+ players (Studio: Test tab, server with 2 players): stealing from a person, Frying Pan hits, flattening, two people racing for loot.
2. Balance: time to floor 2, 3 and first rebirth.
3. Real art and sound. The map and models are plain parts, and sounds are Studio's built-in ones.
4. Publish privately, test saving, add session locking to DataService so fast server hops can't lose or copy progress.
5. Collection book and mutations (gold, rainbow) for long-term goals.
6. Game passes, codes, icon and thumbnail.
