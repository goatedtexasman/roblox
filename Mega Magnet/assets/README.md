# Mega Magnet models

Made in Blender from code. Edit `items/<Id>.py`, never the outputs.

| Here | What it is |
|---|---|
| `items/` | The design of each model |
| `kit.py` | Shapes, colours, baking and export |
| `build.py`, `render.py` | `python build.py OldBucket TrashMagnet`, then `python render.py out.png hero` (needs `pip install bpy`) |
| `models/<Id>.glb`, `.png`, `.json` | Mesh, its texture with soft shadows baked in, and sizes, offsets, pivots in studs |
| `blend/` | The same models to open in Blender. Hand edits are lost on the next build. |
| `pack.py`, `import.js` | All models in one file, then into Roblox. Every upload is permanent on the owner's account, so ask first. |
| `roblox.json`, `RigModels.model.json` | The uploaded ids, and the ready models that `rojo build` puts in the place |

## In the game

- `src/client/Rig.luau` draws them from `ReplicatedStorage.RigModels`. `src/shared/Models.luau` says which helicopter or magnet has a model and where its rotors and rope sit. The rest are still gray blocks.
- 1 unit = 1 stud, front is -Z. The origin is the point the game moves: `heli` for a helicopter, `magnet` for a magnet. `offset` in the json is a mesh's middle from that point.
- The painter sets the Color of the `paint` mesh. Its texture is see-through where paint shows, `rusty` for Old Rust and `clean` for the rest, and each is a `SurfaceAppearance` in Overlay mode.
- `finish(factory="F6E7C1")` gives a helicopter its own colour until the first paint job: its `rusty` texture is then solid. The Crop Duster uses this.
- `CropDuster` is modelled but not uploaded, not in `All.glb` and not in the game yet. `import.js` only knows one big upload, so it needs a per-model upload first.
- The skids touch the ground 2.9 studs under the origin, which fits the parked height of 3.3 on the 0.4 pad.
- The magnet's face is 1.5 studs under its origin, as before.
