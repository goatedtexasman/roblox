# Drop A Safe

Haul a safe up the tower, drop it off the edge, and grab what falls out before someone else does. Bring the loot to your base to earn cash, buy better safes and higher floors, and rob your neighbours.

The idea, the research behind it and what to build next are in [docs/DESIGN.md](docs/DESIGN.md).

## Play it

Open `Drop A Safe.rbxlx` in Roblox Studio and press Play. The file is not in git; make it again any time with:

    rojo build default.project.json -o "Drop A Safe.rbxlx"

Controls: **E** use, **F** drop the safe, **G** upgrades, click to swing the Frying Pan. Touch and gamepad have buttons for the same things.

Saving only works once the place is published and Game Settings > Security > Enable Studio Access to API Services is on. Playtests in Studio use their own save, separate from the live game.

## Where things are

| Folder | What is in it |
|---|---|
| `src/shared/Config` | All the numbers and lists: `Safes`, `Loot`, `Tower`, `Upgrades`, `World` (map layout), `Game` (everything else). Balance changes only touch this folder. |
| `src/shared/Util` | Luck rolls, safe and loot models, number formatting |
| `src/shared/Remotes.luau` | Every client/server message |
| `src/server/World` | Builds and finds the map: one builder each for ground, tower, yard, bases, props and scenery, plus lighting |
| `src/server/Services` | One file per system (below) |
| `src/client/Controllers` | One file per screen or effect: HUD, shop, drop button, guide line, prompts, effects |
| `src/client/UI` | Fonts, colours, buttons, phone and desktop layouts, banners |
| `src/client/Effects` | Shared pieces for effects: debris, bursts, camera, sounds (`Master` in `Sounds.luau` sets the volume of everything) |
| `tests` | Scripts that play the game inside a running playtest |
| `tools/simulate.js` | Pretend players that show how long each purchase takes. Run it after changing prices. |
| `tools/studio.js` | Pushes code into an open Studio, plays, stops, reads the log |

| Service | Does |
|---|---|
| DataService | Load, save, the only place player values change |
| CarryService | The safe or loot over a player's head |
| SafeService | Buying, dropping, falling, smashing |
| LootService | Loot on the ground and who may grab it |
| PlotService | Bases, pedestals, income, selling, stealing, locking, Grandpa's NPC base |
| StunService, PanService | Getting flattened, the Frying Pan |
| TowerService, UpgradeService | Lifts; upgrades and rebirth |
| PropService, EventService | Smashable cars and stalls; Lucky Minute and airdrops |
| DebugService | Studio-only cheats, listed at the top of the file |

## Change it

1. Edit files in `src`.
2. Get them into Studio with `node tools/studio.js push`, or run `rojo serve` and connect the Rojo plugin.
3. Check it: `node tools/studio.js fresh` (plays from zero and leaves your Studio save alone), then `node tools/studio.js run Client tests/loop.client.lua`. Every line should say PASS. `fresh` is silent; `tests/edges.client.lua` (run `tests/cash.server.lua` first) and `tests/sounds.client.lua` cover the rest.

`push` also bakes the map into Workspace so you can see it without playing. The game uses a baked map if there is one, so after changing `MapBuilder` or `World`, push again (or raise `Version` in `World`). Hand edits to the map in Studio are lost on the next push.
