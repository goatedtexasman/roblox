# Loot models

The 30 items that fall out of safes, modelled in Blender. `renders/lineup.png` shows them all.

| Here | What it is |
|---|---|
| `STYLE.md` | Art rules. Read before designing anything. |
| `items/<Id>.py` | The design of each item. **Edit these**, not the outputs. `<Id>` matches `src/shared/Config/Loot.luau`. |
| `kit.py` | Shared shapes, colour palette, checks, rendering and export |
| `build.py` | Builds one or more items |
| `lineup.py` | Puts all items into one file and one picture |
| `models/<Id>.glb`, `.json` | Finished model; its size, mesh list, triangle count and any `problems` |
| `models/AllLoot.glb`, `.json` | All items in one file, for a single upload; per mesh: item, kind, colour, offset and size |
| `blend/<Id>.blend` | The same model to open in Blender. Hand edits are lost on the next build. |
| `renders/<Id>.png` | 3/4 front, front, back, side, and how it looks from 60 studs |

## Change or add an item

From this folder (Blender 5.2 or newer must be on the PATH):

    blender -b --factory-startup -P build.py -- Duck
    blender -b --factory-startup -P lineup.py

Look at `renders/Duck.png`, repeat until it is right, then run the second command.

Triangle savers: `segments=1` on small bevelled boxes (44 triangles instead of 108), `bevel=0` on small cylinders, `detail=2` on small balls, and the `cull` or `trim` helper found in several item files, which deletes faces hidden inside other pieces.

## Into Roblox

- 1 Blender unit = 1 stud, front on Roblox -Z. The origin is over the middle, 1.8 studs above the lowest point, so every item stands at the same height. The importer may change scale and rotation, so compare each MeshPart with `size` and `offset` in `AllLoot.json`.
- A mesh named `<Id>` is the body and uses the shared `palette.png` as its texture, with Color white and Material SmoothPlastic.
- `<Id>_glow_<colour>`: Material Neon, Color from the json. `<Id>_glass_<colour>`: Material Glass, Transparency about 0.7, Color from the json.
- `offset` is where the middle of a mesh sits relative to the item's origin.
- Uploaded on 2026-12-22 with the owner's OK. `roblox.json` holds the asset id.
- `node import.js build` puts the uploaded models in the open Studio as `ReplicatedStorage.LootModels.<Id>`, which `Models.Loot` uses. It sets sizes, positions, materials and colours, and is safe to repeat. Then save or publish the place, since `rojo build` does not include them.
- After changing a model: rebuild, run `lineup.py`, move `roblox.json` aside, then `node import.js upload` and `build`. Every upload is a permanent asset on the owner's account, so ask first. Studio must allow the `models` folder under MCP Permissions > Local file access.
- Neon washes light green out to yellow, so `import.js` uses a deeper green for slime.
