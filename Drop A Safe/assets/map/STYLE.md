# Map art style

The map must look like it comes from the same toy box as the loot. Read `../loot/STYLE.md` for the
feel (chunky, squashy, rounded, bold silhouettes, one joke per piece) and look at
`../loot/renders/lineup.png`. This page adds what is different for the map.

**Look.** A chaotic toy theme park built around a tower for dropping safes. Bright, saturated, sunny.
Fat rounded shapes, thick trims, visible bolts, wonky details. Never realistic, never a plain box,
never a texture. A kid should be able to say what every piece is, and grin at some of them.

**Read it from far and near.** Most of the map is seen from 60 to 300 studs away, and then players walk
right past it. Big shapes and strong colour blocks first, then a few large details. Nothing thinner
than 0.25 studs. Bevels 0.12 to 0.5, bigger on bigger pieces.

**Colour.** Names from `PALETTE` in `../loot/kit.py`. Two or three main colours and one accent per piece.
Neighbouring pieces of one theme must contrast: floor light, columns strong, core quieter, so the
players and the safes stay the loudest things. Leave the kit's light-to-dark gradient on, except
on eyes, letters and hazard stripes.

**Faces** are for a few characters only (some floor decorations, a prop or two), not for structure.

**No touching planes.** Two faces in the same place flicker. Sink pieces into each other by 0.1 or more, or
lift them at least 0.05 apart. Never leave a paper-thin gap between big surfaces.

**Triangles.** Phones draw this whole map at once. Stay under the budget in the table; less is better.
`segments=1` on bevels, `bevel=0` on small bits, `detail=2` balls, `sides=8..12` cylinders, and `cull()`
for faces nobody can see (undersides on the ground, ends that stack). One mesh per piece, plus at
most one glow colour, two if the table says so. No glass.

**Text.** Real words are drawn by the game on flat signs. Only chunky "$", arrows and symbols in models.

**Originals only.** No real brands, no characters or props from other games, films or shows.

## Space

1 Blender unit = 1 stud. A player is about 2 wide and 5 tall (the grey figure in the renders).
Author with Z up and the FRONT facing -Y. The origin is exactly where the table says: `finish()` does
not move or scale anything. In Roblox, author (x, y, z) becomes (-x, z, y), so the front is -Z.

Models are only for looks: nothing in them can be touched. What players and safes hit are simple
hidden shapes, declared with `hull(...)`. Give a hull to anything a player would expect to bump into, and
only there. The hulls also draw the map when the models are not imported, so give them a colour.
Do not declare hulls for pieces marked "game" in the table: the game code makes those itself.

## Tower pieces

The tower is 56 x 56. Every floor has a theme, and the storey above floor n uses the theme of floor n.
Themes: Site (building site), Candy, Jungle, Ice, Disco, Volcano, Space. The lobby on the ground uses
LobbyCore and the Site column and truss. A player walks with a safe overhead, throws it off any
edge, and jumps after it, so the shape limits below are strict.

| Piece | Exactly | Budget |
|---|---|---|
| `<T>Slab` | A quarter of the floor. Covers x 0..28, y -28..0; the outer edges are x = 28 and y = -28. The game places 4, turned 90 degrees each. Origin: middle of the tower, at walking height. The walking surface is FLAT at z = 0: grooves may go down 0.15, raised bits at most 0.08. The outer 2 studs are a black and yellow hazard edge in every theme (chunky diagonal stripes; may be styled, must stay obvious). Slab is 2 thick, then a skirt down to about -3.4 and themed drips, icicles, vines, bulbs or cables along the outer edges down to -9 at most. May stick out past 28 by 0.5 at most. Players look up at it from below, so give the underside a simple pattern. Seams at x = 0 and y = 0 should fall on a natural line of the pattern. The middle 10 x 10 is hidden by the core. game | 1800 |
| `<T>Core` | Tower core, 10 x 10 (x and y within +-5.1), z 0..20, all four sides, stacks on itself and gets stretched up to 13%. Big windows, about 6 x 10, some lit (one glow colour). Origin: bottom middle. Open top and bottom. game | 900 |
| `<T>Column` | Corner column, fills a 3 x 3 square, may reach +-1.9. z 0..15, stacks on itself. Looks right from all sides. Origin: bottom middle. game | 300 |
| `<T>Truss` | Bracing between two columns, seen from outside and inside. x -23.7..23.7, y -0.9..0.9, z 0..30, stacks on itself and gets stretched up to 40% in height. Big and open, so you can see through it. Origin: bottom middle. | 800 |
| `<T>DecorA`, `<T>DecorB` | Two show pieces that stand on the floor. Within 3.5 studs of the origin, at most 13 tall. The front faces the edge of the floor. Origin: on the floor, middle. Bring hulls. | 1600 |

Space is the top floor, so it has no Core, Column or Truss.
`pieces/tower/Candy.py` is the reference: match its look and level of finish. It has a `hazard(p)` helper to copy.

## Tower top and signs

| Piece | Exactly | Budget |
|---|---|---|
| `LobbyCore` | As `<T>Core`, for the ground storey: a cheerful bank lobby tower. | 900 |
| `TopSafe` | The landmark of the game: a giant golden safe on a pedestal. Pedestal 10 x 10, z 0..20 (space theme, indigo and purple). Plate 20 x 20 at z 20..22. Safe 26 x 26 x 26, centre z = 35, with the same big door and spoked wheel on the front AND back, "$" on both sides, fat rounded edges, hinges, rivets. Origin: floor level, middle. Hulls: pedestal, safe. | 3000 |
| `TopCrane` | Cartoon tower crane on top of the safe, black and yellow. Mast 3.6 wide from z 0 to 24, arm along X at z 23 from x -34.5 to 34.5, cabin at x = 4.5 under the arm, counterweight at x = -28, red glow beacon on the apex, a cable at x = 26 with a huge cartoon anvil whose bottom is at z = -6. Within y +-4. Origin: top middle of the safe. | 2500 |
| `LuckBoard` | Fairground frame round a 30.4 x 10.4 sign, with bulbs. The game's sign surface is at y = -0.4: leave that rectangle open or flat behind it. Outside at most 33 x 13, y from -0.9 to 0.5. Origin: middle. | 700 |
| `TitleSign` | The big "DROP A SAFE!" marquee frame round a 45 x 13 sign (surface at y = -0.4, as above). Outside at most 48 x 16, y from -1.2 to 0.6, bulbs all round, stars or small safes on the corners. Bold red and gold. Origin: middle. | 1400 |
| `CoreSign` | Frame for the signs on the tower core: a 9 x 6 sign with its middle at z = 0 and a 9.6 x 2.2 title sign with its middle at z = 4.3, both with their surface at y = -0.3. Outside within x +-5, z -3.6..5.8, y -0.5..0.3. Navy and gold. Origin: middle of the 9 x 6 sign. | 400 |
| `LiftPad` | Rim round a glowing 9 x 9 pad whose top is at z = 0.5. Outside 10.6 x 10.6, open 9 x 9 middle, at most 0.6 tall so players walk over it. Sci-fi elevator look with four fat arrows pointing up at the corners (flat). Origin: ground, middle. | 400 |
| `LiftGate` | Arch over the ground lift. Posts at x = +-7 (within 2.4 square), 9 studs of free height and x -5.5..5.5 open between them. Beam with a flat 16 x 4 space for the word LIFT on front and back: middle at z = 17.2, surfaces at y = -1.3 and 1.3. A big green arrow pointing up on top, to z = 26. Origin: ground, middle. | 1200 |

## Safe yard

The stands are in a row along X, 13 apart. Players arrive from the BACK side (+Y), so make both sides good.

| Piece | Exactly | Budget |
|---|---|---|
| `YardFloor` | Deck 84 x 22, flat walking surface at z = 0.15, bottom at z = -0.1, bevelled rim and a bright border. A round spot under each stand: x = -32.5, -19.5, -6.5, 6.5, 19.5, 32.5, y = 1. Origin: middle, ground. | 900 |
| `YardStand` | Podium for a safe: 9 x 9 (within 9.6), top flat at z = 1.5. Round-cornered steel plate with bolts and a dark band; the game adds a coloured glowing ring at z 0.8 to 1.2 that sticks out to 9.6, so leave that band plain and within 9. Origin: ground, middle. game | 400 |
| `YardAwning` | One piece behind the stands: posts at the six stand positions in X, y = 0, z 0..15; a striped red and white awning x -42..42, sloping from z 16.4 at y = -4 to z 14.4 at y = 4 with scalloped edges; on top a fairground sign frame for a 44 x 7.6 sign with its middle at (0, 0, 21.5), surfaces at y = -0.8 and 0.8, outside at most 47 x 10.4, bulbs all round (one glow colour). Origin: ground, middle. | 3500 |
| `YardFence` | Side fence along Y, 19 long, 5 tall, 1.2 thick: chunky yellow and black safety fence. Origin: ground, middle. Hull: one box. | 500 |
| `HelpSign` | Frame and posts for a 16.4 x 11.4 sign with its middle at z = 9.5 and its surface at y = 0.5 on the BACK (+Y). Wonky, friendly, with a big pointing hand or arrow. Origin: ground, middle. | 900 |
| `StartArrow` | Fat 3D arrow pointing down, 11 wide, 11 tall, 1.8 thick, bottom tip at z = 0, bright green with a white outline, with a flat 6 x 5 space on both sides for the word FREE (middle at z = 8). Origin: the tip. | 200 |

## Bases (one per colour) and Grandpa's Garage

The pad is 62 x 46 (x +-31, y +-23). The front, y = -23, faces the tower and is open. Origin: ground
level of the pad's top (z = 0 is where players walk), middle. Loot pedestals stand at x = -22, -11, 0, 11, 22 and
y = 14 and -1. Everything within x +-28, y -23..20 must stay clear up to z = 15. A see-through dome box
64 x 48 x 16 appears around it when it is locked.

| Piece | Exactly | Budget |
|---|---|---|
| `Base<Colour>` | Red, Orange, Yellow, Green, Blue, Purple: the same mesh in six colour sets. A toy-castle-meets-vault hideout: floor (flat at z = 0, outer edge down to z = -1) with a light carpet from the front to the back; walls 1.5 thick and 9 tall on both sides (x = +-31) and the back (y = 23), fat posts at the corners and side middles up to z = 18, open roof frame, bunting on the front beam, flower boxes at (+-24, -25.6), two "$" banners at the front posts. On the back wall a frame for a 26 x 5 sign, middle z = 11.5, sign surface at y = 22.5 facing -Y. game (walls and floor), hulls for posts and flower boxes | 4500 |
| `Pedestal` | Loot stand 5 x 5, 2.5 tall, flat top at z = 2.5. White and pale grey with a gold trim: must look good beside every colour. Origin: bottom middle. game | 300 |
| `LockPad` | Rim round a glowing 7 x 7 pad, top at 0.5; outside 8.4 x 8.4; chunky padlock symbol pieces at the corners or a keyhole. Origin: ground, middle. | 400 |
| `SpawnPad` | Rim round a glowing 8 x 8 pad, top at 0.4; outside 9.4 x 9.4, stars at the corners. Origin: ground, middle. | 300 |
| `Garage` | Grandpa's Garage, the base anyone can rob: a sagging, patched wooden barn-garage on the same pad. Walls to z = 17 on both sides and the back (same places as above), a gable roof along Y with the ridge at z = 30 overhanging by 2 (steep enough to see inside from the front), mismatched patches, bent chimney at (19, 10), rolled-up door at the front (free height 13 below it), oil stains, a frame for a 28 x 5 sign at the front (middle z = 20.5, surface y = -25, tilted 2.5 degrees), and on the back wall inside a frame for the 26 x 5 sign (as above). Funny and a bit sad. game (floor, walls), hulls for upper walls, roof and front posts. | 6000 |
| `GarageJunk` | Same origin. What lies outside: tyre stack at (-36, -17), three oil drums near (36, -16), a rusty car on bricks near (-40, 3) about 6 x 13, a crooked warning sign at (19, -28) with a flat 9 x 4.4 board (middle z = 6.4, surface y = -28.5) for the text, plus small jokes (a deckchair with slippers, a garden gnome, a lost sock). Hulls. | 4500 |

## Props

Things that get wrecked by safes, all over the plaza. About 13 studs across at most, origin on the ground, front to -Y.
Hulls about as big as the model, so a safe lands on top of it. Each has one joke.

| Piece | Exactly | Budget |
|---|---|---|
| `CarRed`, `CarBlue`, `CarPurple` | Fat toy car, 6 x 12, 5.8 tall | 1400 |
| `Taxi` | Its own shape, not only a yellow car. Flat 3 x 1.2 roof sign for text, front surface at y = -1.6, middle z = 6.6, x 0 | 1400 |
| `StallRed`, `StallGreen` | Market stall 10 x 7, 8 tall, striped awning, silly goods | 1300 |
| `Crates` | Stack of three wonky crates, 8 wide, 8 tall | 700 |
| `IceCreamVan` | 6.6 x 12, a giant cone on the roof | 1600 |
| `PortaLoo` | 4.6 x 4.6, 8.8 tall, someone is inside | 900 |
| `VendingMachines` | Two side by side, 9 x 3.8, 7.6 tall | 1000 |
| `PropPiano` | Upright piano 8.4 x 5.5, 5.5 tall, with a stool (not the loot piano that bites) | 1100 |
| `Barrels` | Four, 7 x 6, 8.4 tall | 800 |
| `PhoneBox` | 4.6 x 4.6, 9.3 tall, not a copy of a real country's design | 900 |
| `Skip` | Overfull rubbish container 10.6 x 6 | 1200 |
| `HotDogStand` | 8 x 4, a giant hot dog on top, 11 tall | 1300 |

## Scenery and ground

| Piece | Exactly | Budget |
|---|---|---|
| `TreeRoundA/B/C` | Fat cartoon trees, about 12 wide and 18 tall, three greens and shapes. Origin: ground, middle, trunk goes 0.5 below. Hull: trunk, 2.6 thick | 500 |
| `TreePineA/B` | Chunky layered pine, 11 wide, 19 tall. Same hull | 400 |
| `Bush`, `Rock` | Bush 8 x 6 x 4. Rock group 7 x 6 x 5 with moss (hull) | 250 |
| `Tuft` | Grass tuft with a few flowers, 3 wide, 1.5 tall | 120 |
| `Lamp` | Lamp post 16.5 tall, 2.6 base, warm glow globe. Hull: 1 thick post | 400 |
| `Bench` | Bench 9 x 3, seat at 2.4, back at +Y (it faces -Y), and a flower bed 11 wide at y = 11. Hull for the bench | 900 |
| `CloudA`, `CloudB` | Puffy cloud, about 80 wide, 35 deep, 30 tall, flat-ish bottom. White, very soft. Origin: middle | 500 |
| `Hill` | Grassy hill: the top half of a ball of radius 50, origin at the ball's centre, faceted softly, darker patches, never more than 1.5 studs away from the ball. The game scales it and makes the hull | 500 |
| `Mountain` | Far-away rounded mountain: top part of a ball of radius 100, origin at its centre, layered pastel greens | 300 |
| `PlazaWedge` | 1/14 of the plaza (25.714 degrees), centred on -Y, from the middle to radius 138; the game places 14 around the tower. A giant target seen from 600 studs up: red ring radius 0..44 at z 0.66, white 44..66 at 0.6, red 66..90 at 0.5, sand 90..135 at 0.4, blue-grey kerb 135..138 at 0.3. Big paving stones with grooves (down 0.12 at most), curved with the rings, a few cracked or odd ones. Walking surfaces flat. Edges between wedges must fit exactly and look like normal grooves. Sides may be open. | 1500 |
| `Path` | Path to a base, 14 wide (x +-7), y -17.25..17.25, flat surface at z = 0.35, sand paving with a chunky kerb on both sides (to z = 0.5). Origin: ground, middle | 500 |

"game" means: do not declare hulls for it, the game makes them.
