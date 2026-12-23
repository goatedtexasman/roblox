# Safe models

The six safes, modelled in Blender with the loot kit. `renders/lineup.png` shows them all, fronts above and backs below.

| Here | What it is |
|---|---|
| `STYLE.md` | Art rules. Read before designing anything. |
| `items/<Id>.py` | The design of each safe. **Edit these**, not the outputs. `<Id>` matches `src/shared/Config/Safes.luau`. |
| `kit.py` | `../loot/kit.py` with safe settings: real size, 3,000 triangles, stops if a safe leaves its box |
| `build.py`, `lineup.py` | Build safes; put all six into one file and one picture |
| `models/`, `blend/`, `renders/` | Outputs, the same kinds as in `../loot` |

## Change a safe

From this folder (Blender 5.2 or newer on the PATH):

    blender -b --factory-startup -P build.py -- Gold
    blender -b --factory-startup -P lineup.py

## Into Roblox

- The origin is the middle of the invisible 5 x 5 x 5 collision box, the lowest point is 2.8 studs below it, and the front is Roblox -Z. `Models.Safe` welds the meshes to that box, so looks never change the physics. Without `ReplicatedStorage.SafeModels` it draws the old part version.
- From `../loot`: `node import.js upload safes` once (a permanent asset on the owner's account, so ask first; Studio must allow this `models` folder under MCP Permissions > Local file access), then `node import.js build safes`, which is safe to repeat. Then save the place.
- Uploaded on 2026-12-22 with the owner's OK. `roblox.json` holds the asset id.
- To upload a changed version, move `roblox.json` in this folder aside first.
