# Pet models

The pets sold in the shop, modelled in Blender with the loot kit. `renders/lineup.png` shows them all.

| Here | What it is |
|---|---|
| `STYLE.md` | Art rules and what each pet is |
| `items/<Id>.py` | The design of each pet. **Edit these**, not the outputs. `<Id>` matches `src/shared/Config/Pets.luau` |
| `kit.py` | `../loot/kit.py` with the origin on the ground between the feet |
| `models`, `blend`, `renders` | Outputs, as in `../loot/README.md` |

From this folder:

    blender -b --factory-startup -P build.py -- Pig
    blender -b --factory-startup -P lineup.py

## Into Roblox

The owner approved one upload on 2026-12-23. It is done: the id is in `roblox.json`. Without `PetModels` the game draws a round stand-in (`Models.Pet`). Another upload is permanent and separate, so ask the owner first. Then, from `assets/loot`, `node import.js upload pets` and `node import.js build pets` make `ReplicatedStorage.PetModels.<Id>`. Studio must allow this folder's `models` under MCP Permissions > Local file access.
