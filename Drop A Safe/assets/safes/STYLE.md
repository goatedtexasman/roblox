# Safe art style

Six safes, bought in this order: Rusty, Steel, Gold, Diamond, Lava, Void. They follow `../loot/STYLE.md` (chunky, toy-like, rounded, no thin bits, no touching planes, no real brands) with these differences.
`items/Steel.py` is the reference: match its look, proportions and level of finish.

**It is a safe first.** From 60 studs anyone must see "a safe": a heavy box about 5 studs wide with one big door on the front (-Y) that has a wheel, dial or handle and hinges. The body fills most of the 5 x 5 x 5 collision box. Decoration goes on top of that, never instead of it.

**Not the same box in another colour.** Each safe has its own body shape, its own door and handle, its own feet, and one feature on top that changes the silhouette. If you painted all six grey you should still tell them apart. Each one must also look clearly more expensive than the one before.

| Id | Idea | Main colours |
|---|---|---|
| Rusty | Found in a dump: lopsided, dented, patched, square door hanging crooked | rusty browns, orange rust |
| Steel | Bank vault: clean, armoured, round door, red ship's wheel | steel, dark grey, red |
| Gold | Rich show-off: rounded treasure-vault shape, ornaments, shiny trims | gold, dark gold, one rich accent |
| Diamond | Cut like a gem: faceted body and crystal cluster | cyan, sky, white, blue |
| Lava | Chunks of black volcanic rock split by glowing lava | charcoal, dark red, glowing orange |
| Void | Alien relic holding a black hole: floating pieces, eye or portal door | plum, purple, glowing magenta |

**All sides count.** Players carry it overhead, throw it off a tower and watch it spin, so design the back, sides, top and underside too.

**Size.** Model at real size, 1 unit = 1 stud, around the origin (the middle of the collision box). Lowest point exactly z = -2.8, and the safe must stand level on several feet. Nothing outside x -3.2..3.2, y -3.5..3.2, z -2.8..3.6. The build stops if that is broken. Keep the underside mostly closed and fairly flat, since hands hold it there.

**Limits.** 3,000 triangles, 3 meshes (each glow or glass colour is a mesh). Glow is for Lava and Void, or one small accent on Diamond. Glass is see-through in the game, so back it with something solid.

**Checking.** Look at the render after every build. Is it a safe at a glance? Does it beat the one before it? Does anything float by mistake, poke through or flicker? Fix the weakest thing and build again, 3 to 5 rounds.
