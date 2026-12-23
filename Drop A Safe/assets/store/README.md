# Store art: icon and thumbnails

Pictures for the Roblox page, built in Blender from scripts so they can be changed and rendered again.

| Here | What it is |
|---|---|
| `final/` | Finished pictures, ready to upload. `icon_b` is the pick, `icon_c` the spare. `pass_*` are the game pass pictures. |
| `scenes/<name>.py` | One picture each: who stands where, the camera, the light. **Edit these.** |
| `artkit.py` | Characters, safes, tower, effects, camera, lights. Uses the real models from `../loot`, `../safes` and `../map`. |
| `map-layout.json` | Where every map piece stands, for `Art.map()`. A copy of `../map/preview/layout.json`; copy it again after the map changes (`node ../map/preview.js` makes it). |
| `render.py`, `compose.py` | Scene to picture, then colour, outline and size |
| `passkit.py` | Studded letters and the clear background for `scenes/pass_*.py`, which need no `compose.py` |
| `renders/` | Raw renders and phone-size previews, not in git. Render again to get them. |

From this folder, with Blender 5.2 on the PATH:

    blender -b --factory-startup -P render.py -- icon_b --draft     (quick look, leave out --draft for the real one)
    python compose.py icon_b --outline 7

`scenes/kit_test.py` shows everything the kit has, `scenes/map_test.py` the real map.

## Art rules

- One idea per picture, readable at phone size. Check `renders/<name>_small.png` first. Three seconds, no words needed.
- One huge hero, then one thing it reacts to. Everything else is quieter, smaller or further away. Big faces, big emotion, real poses: lean, twist, bend, never standing straight.
- Only what is really in the game: real loot, real safes, the tower, the bases. Nothing from other games.
- Roblox rule: thumbnails may not show violent contact. The Frying Pan may be held or raised, never touching anyone, and nobody is crushed. No gambling look either (slots, chips, dice).
- Hand-made, not AI-made: a clear joke, uneven spacing, a deliberate colour plan (two main colours plus one accent), empty space. No glow on everything, no confetti everywhere, no rays behind the hero, no centred line-up of random objects, no big arrows or red circles.
- Keep important things off the bottom edge and corners of thumbnails. Icons get cropped to rounded corners.
- Words are optional: at most the game's name, never on the icon. Pass pictures may say "2X" or "VIP".
- One mascot in every picture: yellow skin, tall spiky brown hair, red shirt, blue trousers. Closed safes are always `game_safe`, the real model.
- The map in a picture is the real one: `map()` for all of it, `piece()` for single pieces, `real_tower()` for a shorter tower. Moving pieces closer together to make a shot work is fine; inventing places is not.
- White outlines on the icon only, never on thumbnails.

## For a designer working on one scene

1. Read this page, `artkit.py` (every helper is there, with a docstring) and `scenes/kit_test.py`, and look at `../loot/renders/lineup.png`.
2. Write only `scenes/<your name>.py`. If you need a shape the kit lacks, make it in your scene with the shape functions. Don't edit the kit: other scenes use it.
3. Render with `--draft` (about 6 seconds), run `compose.py --draft`, and **look at the picture and the small one**. Expect 8 or more rounds: fix the weakest thing each time. Check: does the hero fill the frame? Do limbs, hands and props really touch? Does anything float, poke through or get cut off badly? Is the face lit and readable? Is it funny?
4. When it is good, render without `--draft`, compose, and look at the file in `final/` once more. Note the compose options you used in the first line of your scene file.
5. No git, no Roblox Studio, no downloads, and stop no programs you did not start.
