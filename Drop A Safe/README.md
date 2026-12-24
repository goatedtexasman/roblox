# Drop A Safe

Haul a safe up the tower, drop it off the edge, and see what falls out. Bring the loot to your base to earn cash, buy better safes and higher floors, and rob your neighbours.

The idea, the research behind it and what to build next are in [docs/DESIGN.md](docs/DESIGN.md).

## Play it

Open `Drop A Safe.rbxlx` in Roblox Studio and press Play. The file is not in git; make it again any time with:

    rojo build default.project.json -o "Drop A Safe.rbxlx"

Controls: **E** use, **F** drop the safe, **G** upgrades, **B** shop, hold **Shift** or **Q** to sprint, **R** zip home once you own it, click to swing the Frying Pan. Touch and gamepad have buttons for the same things.

Saving only works once the place is published and Game Settings > Security > Enable Studio Access to API Services is on. Playtests in Studio use their own save, separate from the live game.

## Where things are

| Folder | What is in it |
|---|---|
| `src/shared/Config` | All the numbers and lists: `Safes`, `Loot`, `Tower`, `Upgrades`, `Passes` (game passes), `Pets`, `World` (map layout), `Lighting` (sun, shadows, colours, phone version), `Reveal` (how long the drop cutscene lasts), `Vault` (the Robux ladder), `Pans`, `Game` (everything else). Balance changes only touch this folder. |
| `src/shared/Util` | Luck rolls and odds, who has which game pass, safe and loot models and their tags, the two fonts, number formatting |
| `src/shared/Remotes.luau` | Every client/server message |
| `src/server/World` | Builds and finds the map: one builder each for ground, tower, yard, bases, props and scenery, plus lighting |
| `src/server/Services` | One file per system (below) |
| `src/client/Controllers` | One file per screen or effect: HUD, shop, drop button, guide line, prompts, effects. `AnimationController` moves arms and bodies in code, with no uploaded animations |
| `src/client/Shop` | The tabs of the shop board, one file each (the contract is at the top of `ShopController`), and the odds page Roblox requires for selling luck |
| `src/client/UI` | `Theme` (colours, buttons, text), `Sign` (boards, bulbs, awning, hazard tape, dial), `Showcase` (3D models inside menus), `Banner` (big moments), `RollPlate` (the sign and film bars in the drop cutscene), `Layout` (phone or desktop) |
| `src/client/Effects` | Shared pieces for effects: debris, bursts, camera, sounds (`Master` in `Sounds.luau` sets the volume of every effect; music has its own in `Controllers/MusicController.luau`) |
| `tests` | Scripts that play the game inside a running playtest |
| `tools/simulate.js` | Pretend players that show how long each purchase takes. Run it after changing prices. |
| `tools/studio.js` | Pushes code into an open Studio, plays, stops, reads the log |
| `assets/loot`, `assets/safes` | The loot and the six safes, made in Blender. After an upload, `node assets/loot/import.js build` (or `build safes`) puts them in the open place; then `push`, so the map uses them |
| `assets/map` | The 95 Blender pieces the map is built from; start with its README. They are only looks: what players hit are hidden parts made by the builders in `src/server/World`. They live in `ServerStorage.MapModels`; without it those parts are drawn instead. `node assets/map/import.js build`, then `push`, puts them back |
| `assets/store` | Icon and thumbnails as Blender scenes; start with its README |
| `docs/PUBLISHING.md` | The game description and the steps to go public |

| Service | Does |
|---|---|
| DataService | Load, save, the only place player values change |
| CheckpointService | First-visit funnel and where new players left, for Creator Hub analytics |
| PassService | Game passes: asks Roblox who owns what, opens the purchase window |
| KeptService | Things bought once and kept, sold only in the game: saves who owns them |
| PetService | Which pet follows each player |
| ProductService | Developer products: the one receipt handler |
| PlusService | Roblox Plus perks: daily safe, gold name |
| VaultService | Opening vault boxes, timed 2x cash, chosen pan |
| CarryService | The safe or loot over a player's head |
| SafeService | Buying, dropping, falling, smashing |
| LootService | Loot on the ground. Only the player who dropped it can take it; airdrop loot is for anyone |
| PlotService | Bases, pedestals, income, selling, stealing, locking, Grandpa's NPC base |
| StunService, PanService | Getting flattened, the Frying Pan |
| TowerService, UpgradeService | Lifts; the upgrade tree and rebirth |
| SprintService, ZipService | Sprinting and its stamina meter; the Zip Home ability |
| PropService, EventService | Smashable cars and stalls; Lucky Minute and airdrops |
| CodeService, FriendService | Promo codes (the list is `src/server/Codes`); rewards for inviting friends |
| DebugService | Studio-only cheats, listed at the top of the file |
| LeaderboardService | Fills Map.Leaderboard: most cash held at once and rebirths, saved in two OrderedDataStores |

## The upgrade tree

`Config/Upgrades` holds every stat (levels, prices, what a level gives) and every hexagon (which levels it holds, what opens it, where it sits). The top of that file explains how to add or move one. `Util/Tree` decides what is for sale, for the server and the menu alike, and stops with an error if the hexagons don't cover every level. `Util/Stats` turns levels, game passes and rebirths into income, luck and speed; anything new that boosts a player goes there. The menu itself is `client/Shop/UpgradesPage`.

Upgrades are saved by stat, not by hexagon, so moving, splitting or renaming hexagons never touches a save.

## How the GUI should look

Menus are built like the signs and safes on the map, not like a stock Roblox menu.

- Navy boards with gold frames and 4px corners. Steel plates and a dial for money. Hazard tape means "do this".
- Show the real model (`Showcase`) before you write a word about it.
- Five words or fewer. "!" only for big moments.
- Two fonts, both in `Util/Fonts`. Floating outlined text only in the 3D world, up close. On screen, words sit on something.
- Only the DROP button looks like the DROP button. Confetti and screen glow start at Legendary.
- Two pieces of code read toast text: `AlertController` ("... is stealing your ...!") and `HudController` ("LUCKY MINUTE!" at the start). Don't reword those starts.

After a GUI change, take screenshots and ask the `ai-hater-kid` agent (`.claude/agents`) to roast them.

## Rebirth rewards

Each rebirth gives 1 rebirth point, spent in the REBIRTH tab (`Config/Perks`, `Util/Perks`, `Shop/PerksPage`); points left are rebirths minus what the levels cost, so nothing extra is saved. Safes with `Rebirths` in `Config/Safes` unlock at that count and stand in their own patch of the yard.

## Pets

Four pets, each bought once with Robux and giving one boost, all in `Config/Pets`. They are developer products, so `KeptService` saves who owns them. One follows at a time. `Util/Pets.Boost(player, name)` gives the boost on either side. `PetController` draws the hopping, `Shop/PetsPage` sells them, and the models are in `assets/pets`. Boosts are shares, not fixed amounts, so they stay useful: check with `node tools/simulate.js --pets`, and in a playtest with `tests/pets.client.lua` and `tests/petsave.server.lua`.

## Game passes

2x Cash, 2x Luck and VIP, all in `Config/Passes`. A pass with `Id = 0` is hidden in the live game and free to "buy" in Studio. How to create them is in [docs/PUBLISHING.md](docs/PUBLISHING.md).

- Read them with `Util/Passes` (`Has`, `Multiplier`), on either side. Never save who owns one: free trials and refunds end.
- Anything that uses or shows luck multiplies by `Luck.Boosts(player)`, which covers Lucky Minute and the pass.
- `Luck.Chances` must match `Luck.Roll`, because the odds page shows it to people paying. `tests/passes.client.lua` checks.
- 2x Luck counts as a [paid random item](https://create.roblox.com/docs/production/monetization/paid-random-items): sold only from the odds page, and hidden and switched off for players Roblox says can't have those. A new thing that changes luck must be added to that page.

### Roblox Plus

Subscribers, and the Premium members who are left, get 10% more base cash, a daily safe, a gold name and shiny safes: `Config/Plus`, `Util/Plus`, `PlusService`, `Shop/PlusStrip`. Test with `Debug:Invoke("Plus", true)`. The daily safe holds random loot and comes with something paid, so its odds are on the odds page, and players Roblox restricts get 10 minutes of 2x cash instead.

### The vault

`Config/Vault` is a row of boxes opened in order, the first free, each one a developer product a little dearer than the last. It ends when all are open. Rewards are minutes of 2x cash and looks for the Frying Pan (`Config/Pans`).

- Never sell cash, or safes, for Robux: safes are random and bought with cash, so every safe would become a paid random item.
- `ProductService` is the only place that may set `ProcessReceipt`. It gives a purchase once and confirms it after the save went through. `tests/receipts.server.lua` checks that.

## The drop cutscene

Pressing DROP over the edge sends the camera down beside the safe. The safe lands whole, thumps once for every rarity it climbs (bigger each time, with its odds counting up over it), then rocks, cracks and bursts in a white flash. The world goes dark while loot flickers past as glowing shapes. The last shape is the real one: it gets its colours, leaps at the camera, slams down, and only then the sign says what it is. Legendary and up first shoots into the air and crashes back down; Mythic and Secret are rainbow. The model for it is the egg in Snipe for Animals, from the owner's own video. SKIP (Space, or A on a gamepad) ends it at any point.

- `Controllers/CutsceneController` has the camera and decides when it ends, `Effects/LootRoll` runs the acts in the wreck (players nearby see that part too) with `SafeActor` (the safe), `Rays` (the light behind it) and `UI/OddsTag` (the odds over it). `UI/RollPlate` is the screen, with the black film bars. The loot on screen is a copy that `LootRoll` blows up to one size for everything; the real one stays hidden until the camera is back. `Config/Reveal` has the length of every act. `RevealController` shows the loot to anyone who skipped.
- `LootService` marks the loot with `RevealAt`. Until then every screen keeps it invisible. Nobody but the dropper can ever pick it up, also after a pan hit, so watching costs nothing: bases are the only place to steal from. Airdrops have no owner, so no mystery.
- To see a certain item: `game.ServerStorage.Debug:Invoke("NextLoot", "Universe")` on the server, then drop a safe.

## How the light should look

Soft, bright cartoon daylight: blue shadows that are never black, strong colours, very little bloom. All numbers are in `Config/Lighting`.

- `World/LightingSetup` puts them on the map: sun and colour grading, a shadow for every solid decoration, a coloured bounce light on each tower floor, a little shine on gold.
- `Controllers/LightingController` uses cheaper shadows on touch screens and turns the small ones off.
- Roblox has no global illumination. The bounce lights and the ambient colours stand in for it. Its ambient occlusion only shows at high graphics settings.

## Change it

1. Edit files in `src`.
2. Get them into Studio with `node tools/studio.js push`, or run `rojo serve` and connect the Rojo plugin.
3. Check it: `node tools/studio.js fresh` (plays from zero and leaves your Studio save alone), then `node tools/studio.js run Client tests/loop.client.lua`. Every line should say PASS. `fresh` is silent, and buys everything for pretend. `saved` is too, but loads and saves a separate test save, for checking saving and the leaderboard; `tests/edges.client.lua` (run `tests/cash.server.lua` first) `tests/passes.client.lua` (pretend purchases; `fresh` only), `tests/receipts.server.lua` (made-up receipts; `saved` only), `tests/wreck.client.lua` (aiming at props and what they pay), `tests/moves.client.lua` (arms, pan, leaderboard) and `tests/sounds.client.lua` cover the rest, and `tests/tree.client.lua` the upgrade tree, sprint and abilities. `tests/owner.server.lua`, then `tests/owner.client.lua`, checks alone that nobody can take another player's loose loot. `tests/rebirth.server.lua` with `tests/rebirth.client.lua` (at the same time) covers the rebirth safes and upgrades. `tests/codes.client.lua` and `tests/friends.server.lua` cover promo codes and friend rewards; `tests/plus.server.lua` makes everyone a Roblox Plus member, so run the passes test after it. `node tools/studio.js click Shop.ShopButton Shop.Panel.Tabs.CODES` presses real buttons, for pictures. `node tools/studio.js two` opens two extra windows for a minute and plays two real clients against each other.

`push` also bakes the map into Workspace so you can see it without playing. The game uses a baked map if there is one, so after changing `MapBuilder` or `World`, push again (or raise `Version` in `World`). Hand edits to the map in Studio are lost on the next push.
