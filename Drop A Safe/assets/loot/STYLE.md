# Loot art style

Everyone who designs an item follows this page, so 30 items look like one set.
`items/Duck.py` is the reference: match its look and level of finish.

**The feel.** Chunky, squashy, toy-like cartoon objects, like a vinyl figure you want to steal. The joke in the item's name must be visible in the model without reading the name.

**Shape**
- One bold silhouette you can recognise from 60 studs away. The bottom-right tile of every render shows that size. If you can't tell what it is there, change the silhouette, not the details.
- Exaggerate. Big heads, fat limbs, thick handles, oversized key feature. Nothing thinner than 0.12 studs.
- Rounded edges on everything (bevel 0.06 to 0.15). No bare cubes, no plain spheres.
- Tilt and asymmetry make it alive: a bent hat, a bite taken out, a raised eyebrow.
- Three levels of detail: 1 main mass, 2 to 4 secondary shapes, a few small accents. Stop there.
- It gets carried overhead, spins on the ground and stands on a pedestal, so it must look good from behind and have a stable base. The joke and any face are on the front (-Y).

**Colour**
- Two or three main colours plus one accent, from the palette in `kit.py`. Strong contrast between touching shapes.
- Keep the item's main colour close to its row in `src/shared/Config/Loot.luau`, since players know it by that.
- The kit adds the light-to-dark gradient. Use `shade=False` only for eyes, teeth, screens and labels.

**Faces.** Characters use `i.eyes(...)`, with `look` for expression and thick brows for mood. Eyes sit on the surface, half sunk in, never floating.

**Rarity.** Common: matte, humble, 1 mesh. Uncommon: one fun extra. Rare: a second character or prop. Epic: a glowing part. Legendary: gold or glow, richer shapes. Mythic: glow and a sci-fi or precious feel. Secret: the most striking models in the game.

**Limits.** 2,000 triangles, 3 meshes (each glow or glass colour is a mesh), 4 studs. No text finer than chunky block letters. No real brands or characters from other games, films or shows.

**No touching planes.** Two faces in exactly the same place flicker in the game. Sink pieces into each other, and lift labels at least 0.03 off the surface.

**Checking.** After each build, look at the render and ask: would I know what this is at pedestal size? Is the joke clear? Does anything float, poke through or flicker? Does it look as finished as the duck? Then fix the weakest thing and build again. Expect 3 to 5 rounds.
