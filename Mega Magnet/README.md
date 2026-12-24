# Mega Magnet (gray-block test)

Fly a helicopter with a magnet under it. Everything it touches sticks, the ball grows and swings, and you only get paid if you drop it in your own yard. This version exists to answer one question: is that fun? No shop, pets, passes or art yet. The pitch is [New Roblox game: three core loops](https://claude.ai/artifact/NicevR1Hv8MZXjCdjc1Buv).

## Play it

    rojo build default.project.json -o "Mega Magnet.rbxlx"

Open the file in Roblox Studio and press Play. Fly with WASD or arrows, hold **Space** to lower the magnet, press **E** to drop. Phones have a stick and two buttons.

## Where things are

| File | Does |
|---|---|
| `src/shared/Config.luau` | Every number that changes the feel |
| `src/shared/Items.luau` | What can be grabbed, and how big a haul it needs |
| `src/shared/Swing.luau` | Helicopter and pendulum physics (our own, not Roblox's) |
| `src/shared/Haul.luau` | Weight, value and ball size |
| `src/server/Main.server.luau` | Items, hauls, yards, pay |
| `src/server/World/MapBuilder.luau` | The block map |
| `src/client` | `Main` flies and draws, `Rig` is one helicopter, `Hud` is the screen |

Each client flies its own helicopter and the server checks grabs and pay. That is fine for a test, but a cheater could fake their position within speed limits.

## Passes if

- a new player grabs something within 20 seconds without being told how
- people start another run without being asked
- at least one person loses a haul to greed and laughs
- it runs smoothly on a real phone

## Check it

`luau tests/shared.test.luau` checks the physics and the numbers without Studio. `node tools/studio.js push` copies the code into an open Studio place.
