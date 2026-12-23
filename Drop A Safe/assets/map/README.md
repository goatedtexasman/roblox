# Map models

The 95 pieces the map is built from, modelled in Blender. `in-game.jpg` shows them in Roblox, `overview.jpg` in a Blender preview.

| Here | What it is |
|---|---|
| `STYLE.md` | Art rules, and the exact size, origin and triangle budget of every piece. Read before changing one. |
| `pieces/<area>/*.py` | The design of each piece. **Edit these**, not the outputs. |
| `kit.py` | The loot kit (`../loot/kit.py`, same palette) with true sizes, `hull()` for solid shapes, `cull()` |
| `build.py`, `build.sh` | Builds pieces into `models`, `blend` and `renders` (not in git) |
| `holes.py` | Finds inside-out or missing faces. Open undersides and stacked ends are normal. |
| `assemble.py` | Puts all pieces into `models/AllMap.glb` and writes `src/server/World/PieceHulls.luau` |
| `preview.js`, `preview.py` | Pictures of the whole map without uploading anything |
| `import.js` | Uploads `AllMap.glb`, or builds `ServerStorage.MapModels` in Studio from the upload |

## How it works in the game

The builders in `src/server/World` place pieces with `Kit.Piece(parent, "CandySlab", cframe)`. Pieces are only
looks. What players and safes hit are plain hidden parts: made by the builders with `Kit.Hull`, or declared with
`hull()` in the piece's script. Without `ServerStorage.MapModels` those parts are drawn instead, so the game still works.

## Change a piece

From this folder, with Blender 5.2 or newer on the PATH:

    bash build.sh tower/Candy CandyDecorA              then look at renders/CandyDecorA.png
    blender -b --factory-startup -P holes.py -- CandyDecorA
    blender -b --factory-startup -P build.py           all of them; NORENDER=1 skips the pictures
    blender -b --factory-startup -P assemble.py

If the upload is refused, the folder has to be allowed in Studio (Assistant settings > MCP Permissions > Local file access); only the owner can. `MODELS` points import.js at another copy of it.

Then move `roblox.json` aside, `node import.js upload` (a permanent asset on the owner's account: ask first),
`node import.js build`, and push the code, which rebuilds the map.
