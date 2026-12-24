# Mega Magnet models

Made in Blender from code. Edit `items/<Id>.py`, never the outputs.

| Here | What it is |
|---|---|
| `items/` | The design of each model |
| `kit.py` | Shapes, colours, baking and export |
| `build.py`, `render.py` | `python build.py OldBucket TrashMagnet`, then `python render.py out.png hero` (needs `pip install bpy`) |
| `models/<Id>.glb`, `.png`, `.json` | Mesh, its texture with soft shadows baked in, and sizes, offsets, pivots in studs |
| `blend/` | The same models to open in Blender. Hand edits are lost on the next build. |

Not uploaded to Roblox and not in the game yet. Every upload is permanent on the owner's account, so ask first.

## Putting them in the game (`src/client/Rig.luau`)

- 1 unit = 1 stud, front is -Z. The origin is the point the game moves: `heli` for a helicopter, `magnet` for a magnet. `offset` in the json is a mesh's middle from that point.
- `OldBucket_paint` is what the painter recolours. Set the MeshPart's Color to the paint and its texture to `OldBucket_paint_rusty.png` for Old Rust, `OldBucket_paint_clean.png` for every other paint. The textures are see-through, so the Color shows. This has only been simulated in Blender: check it in Studio first.
- `OldBucket_rotor` turns around the up axis at its `pivot`, `OldBucket_tailrotor` around the sideways (X) axis at its own. The rotor sits higher than the gray-block one (4.15 studs, not 3).
- `OldBucket_glass`: Glass material, about 0.6 transparent.
- The skids touch the ground 2.9 studs under the origin, which fits the parked height of 3.3 on the 0.4 pad.
- The rope should run from 2.3 studs under the helicopter to the ring 4.05 studs above the magnet's origin, not centre to centre.
- The magnet's face is 1.5 studs under its origin, as before.
