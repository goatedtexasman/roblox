# Rods and the macro

Which Fisch rods the macro can fish with, and which "Reel bar" setting to use.

- Source: the Fisch wiki rod list, <https://fischipedia.org/wiki/Fishing_Rods>, and each rod's own
  page (291 rods). Read on 2026-12-21.
- The wiki and the game change often. A rod's ability can be reworked in any update.
- Everything here is worked out from the wiki text and the macro's code. Only the
  **Luminescent Oath** has been tested on a real reel. "Untested" means nobody has run the macro
  with that rod yet.

## How to read this

- **Reel bar** is the setting in the app.
  - **Either**: the bar stays the normal white bar. "White only" is the stricter choice.
  - **Any colour**: the bar changes colour, or the rod has its own reel UI that may not draw a
    white bar. "Any colour" is the safe pick.
- **Works?**
  - **yes**: nothing changes on screen that the macro looks at.
  - **likely**: something extra appears or the bar changes, but the macro should cope.
  - **untested**: the rod has its own reel UI or an unusual mechanic. Try it and watch.
  - **no**: the macro can't play it, or will stop reeling early. Use another rod.
- **Bar width** comes from Control. The bar is 30% of the track at Control 0, plus 1% for each
  0.01 Control. It fills the whole track at Control 0.7. Enchantments and bait count too (for
  example Herculean +0.2, Controlled +0.15, Magnitude Might +0.25, Snail bait +0.1, Doomed
  -0.15).
  - Wide bars: the reel only counts as over once the brown end markers leave the screen. A bar
    that fills the whole track while the markers are still there is read as a real bar, so
    Control 0.65, 0.7 and above is handled.
  - Narrow bars: bars down to about 1% of the track are recognised, which covers the smallest
    bars in the game (Control around -0.3 and lower, such as Tryhard Rod at -0.37).
  - Both limits were raised recently and have only been checked on test images and the
    Luminescent Oath recording, not yet with a real very wide or very narrow rod.
- **Custom UI**: the wiki marks 80 rods as having their own reel UI. The macro finds the reel by
  the two small brown markers at the ends of the track, a dark track and a bright bar. A custom UI
  might change any of these. The Luminescent Oath's custom UI works. **Pinion's Aria** draws a
  completely different reel and has its own reader (below).
- **Slashes** are short streaks across the fish. Most are thin and quick, and the macro reuses
  the last fish position while one hides the fish line. Coloured slashes don't count as bar in
  "White only".
- **Special Action key**: some rods have extra key presses during the reel (Shift or right-click
  by default). The macro only presses Black Fairy's. Where they are only a bonus, the
  rod still works, just a bit worse.

## Rods that need attention

### Won't work (no)

- **Tranquility Rod**: the reel is a 4-lane rhythm game played with keys. Nothing for the
  macro to track.
- **Remembrance**: two fish on the track, a white one and a dark one. The macro would chase the
  wrong one (the dark fish drains progress), and the white fish looks like bar in both modes.
- **Dreambreaker**: after 40% progress, hold and release are swapped. The macro would push the
  bar away from the fish.
- **Silly Fun Happy Rod**: each reel gets a gag mode. A spinning bar or a bar that jumps around
  breaks tracking. (Its tiny-bar mode should now be fine.)
- **Floatie Rod**: the bar floats upward while the fish is in it. The macro watches a fixed thin
  strip, so the bar leaves the strip and the macro loses it. (Probable; not tested.)

### Very wide or very narrow bars (now handled, not tested in game)

These used to be "no" or risky because of bar size. The macro now handles a full-width bar and
bars down to about 1% (see "Bar width"), so bar size is no longer a reason to avoid them:

- **Cinder Block Rod**, **Dave Rod**: Control 0.7, the bar fills the whole track.
- **Tryhard Rod**: Control -0.37, the bar is a sliver. The macro now sees it, but in the reel
  simulator it keeps the fish inside a 1% bar only 3-11% of the time (the bar is smaller than
  the macro's reaction lag), so expect it to lose most fish. It also has a custom UI, so use
  "Any colour". Marked "untested".
- **Stone Hammer**, **The Boom Ball**, **Anchor n' Chain** (Control 0.5) with Control
  enchantments or Snail bait that push the bar to full width.
- **Bone Blade**, **Duskwire**, **Scarlet Spincaster Rod**, **Thalassar's Ruin** (-0.2),
  **Sword of Darkness** (-0.17) with Control-lowering enchantments (Doomed, Fractured, Tryhard,
  Twisted).
- **NilCaster**'s smallest rolls (about a 5% bar), and **Nates Blade** and **Ancient Idol Rod**
  when their bar grows to full width.
- Rods in this list that have a custom UI (Duskwire, Thalassar's Ruin, Sword of Darkness,
  NilCaster, Nates Blade, Ancient Idol Rod) are still **untested** for that reason.

### Risky or partly supported (untested)

- **Bellona's Waraxe**: two reel minigames at once. The macro locks onto one track only.
- **Noiseform**: the bar must sit in the right zone when a beam strikes. 4 wrong zones end the
  reel, and the macro only follows the fish.
- **Requiem**: every press and release gives progress, but pressing too fast snaps the line.
  The macro toggles the mouse often.
- **Record Breaker**, **Oppressor**: regular key checks or parries. The macro never presses the
  key, so every check is a miss, with a progress and bar-speed (Record Breaker) or
  Control/progress/stun (Oppressor) penalty.
- **Ancient Idol Rod**: during the curse, progress runs backwards while the fish is in the bar,
  and the macro keeps the fish in the bar anyway. (Its full-width meter phase is handled.)
- **Verdant Oath**: the bar splits and a green bar with brown edges opens in the middle. Needs
  "Any colour". The brown edges might confuse the end-marker search.
- **Breeze Caster**: the whole minigame shakes, so the watched strip may slip off the bar.
- **D.R.E.D.**: often two fish on the track. The macro follows whichever line it sees best.
- **Soulseamed Felina**: pink stitches lie across the bar. Try "White only" first so they
  aren't taken for bar.
- **Splitbranch Twig**: a "pick one of 2 fish" choice appears for 5 s after the hook. Not
  known whether it picks by itself.
- **Dutchman's Rod**, **Xorcist**, **Stellarwave Melody**: optional
  key/click bonuses during the reel. The plain reel should still work.
- **NilCaster**, **Random Rod**: random Control each cast (any size is now handled) and a
  custom UI. **Krampus-Kutter** (random Control, no custom UI) is "likely".
- Every other rod with a custom UI is marked **untested** below.

### Rods with their own reader

- **Pinion's Aria** (since 1.0.11). Its reel has no brown end markers, a light track (grey-green
  fading to lavender) instead of a dark one, a glowing bar that stands a little taller than the
  track, and the fish as a stick (cyan at the top) with a feather above it. The usual reading
  took the whole track for the bar. The macro now recognises this UI by itself and reads it its
  own way, whatever the "Reel bar" setting:
  - the fish: the stick's cyan top, just above the bar;
  - the bar: the part of it that stands above the track. With the fish outside it the bar turns
    a dull grey and mauve, but its pale outline stays, so the macro reads the outline. (Up to
    1.0.22 it read the dull bar's place wrong about half the time and steered erratically.)
  - the falling notes (since 1.0.17, `aria.py`): each is followed from where it appears, which gives
    the spot and moment it lands (~1.7 s ahead). The bar stays on the fish and leaves it just in
    time for the note; if both fit in the bar it covers both. A miss costs 10% progress and 15%
    Control, more than a moment without the fish.
  - Resonance (seven notes in a row): the little notes above the fish's feather. The fish then goes
    where the bar goes, so the macro only goes from note to note until one is missed.
  - Checked frame by frame on two recordings (1712x1408 window, 2026-12-24 and 2026-12-26: all
    notes seen, landing times right to ~0.05 s) and in a simulation. Not yet run live.

- **Lullaby** (`lullaby.py`). Only with **Lullaby rod: only hit the metronome** ticked. The macro
  casts and shakes as usual, then clicks each time the needle reaches a coloured part of the dial
  above the reel (the game brightens it then). It never holds the mouse for the bar, so the rod's
  enchants and setup have to land the fish from the metronome alone.
  - **Lullaby stalling** (low-Control enchants): hits the metronome, keeps the bar off the fish,
    and reels only from a catch bar of 25% or less up to 50% (it stops a little early, as the bar
    goes on filling). Near 72% it leaves beats out until the bar has drained. It only presses
    the mouse on a beat, since every press counts for the metronome. Reading checked on one
    recording (Doomed + Tryhard); not yet run live.
  - Checked frame by frame on one recording (six reels, five modes, 2560x1440 screen, 2026-12-29).
    Not yet run live.
  - **The pink star skin** has a see-through ring and a star over the needle. It is found by its
    fixed artwork, and a part counts as reached when it brightens evenly. No stalling yet (its reel
    isn't read). Checked on one recording (six reels, 2560x1440 and scaled down, 2026-12-31); not
    yet run live.

- **Halibut Harpoon** (since 1.0.13). A purple track in a gold frame, a lighter purple bar, a black
  dagger for the fish and a blue "!" bubble where the next harpoons will land. Found by itself,
  whatever the "Reel bar" setting.
  - Harpoons only land with both the fish and the marked spot in the bar (wiki), so the macro moves
    the bar just enough to cover both, and stays there 0.7 s after the bubble goes, because the
    harpoons land for about half a second after it. If the two are too far apart for the bar, it
    follows the fish.
  - Checked frame by frame on one recording (six reels, 1712x1408 window, 2026-12-25). Not yet
    run live. The bar's colour with the fish outside it was not seen in that recording.

- **Black Fairy** (since 1.0.14, `blackfairy.py`). The reel is a black guitar: strings for a track, a
  framed dark block with a cross for the bar, a dagger under a black crystal for the fish. All of it
  is dark grey, so it is matched by shape. Found by itself, whatever the "Reel bar" setting.
  - Soul Judgement (every 5-8 s): a knife shows mid-screen and a line sweeps along it. The macro
    right clicks as the line reaches the hole in the middle (+55% progress, fish stunned 4 s;
    elsewhere +10% or nothing, or the bar stops for a while). The line stays where it was hit, and
    the macro uses that to correct its timing for the next one. The log says how each click went.
    A hit shakes the reel and covers it with smoke; for that moment the bar is kept in place
    without seeing it (since 1.0.20). Since 1.0.22 the bar is also read through
    the smoke where it can be, which shortens that blind moment.
  - Checked on a 1280x720 recording (five reels) and on four Soul Judgements from a video. A
    tester has caught fish and hit Soul Judgements with it live.

### Needs "Any colour"

- **Luminescent Oath** and **Ruinous Oath** (recoloured, shrinking bar), **Castbound**,
  **Verdant Oath** (green bar).
- Every rod with a custom UI: "Any colour" is the safe setting until someone checks the rod in
  "White only".

### Shake phase

- **Steady Rod** doubles the shake button size. Shake detection accepts rings up to 22% of the
  window height, so it should still be found. If shakes are missed with this rod, raise
  `MAX_DIAM` in `shake.py`.
- No other rod changes the shake buttons. Lure Speed and "instant catch" baits only shorten
  the wait for a bite.

## All rods

Bold rows need attention. Counts: 291 rods; **yes** 177 (1 of them tested), **likely** 33,
**untested** 76, **no** 5.

| Rod | Reel / shake effect | Reel bar | Works? |
|---|---|---|---|
| Abaia's Spite | Abilities are stat, mutation or extra-fish effects only. Wide bar (Control 0.35). | Either | yes |
| Abyssal Specter Rod | Stats/progress bonuses only. | Either | yes |
| **Acidgrinder** | A charge meter fills while you hold the mouse (more progress speed). | Either | likely |
| Adventurer's Rod | Stats/progress bonuses only. | Either | yes |
| Anchor n' Chain | Control 0.5: very wide bar (80%); full width with enchants is handled too. Two fish per catch. | Either | yes |
| **Ancient Idol Rod** | Random states: a curse that reverses progress (fish should be outside the bar), a golden state, a meter above the bar; when the meter fills Control becomes 1.0 (full bar, which is handled). | Any colour | untested |
| Antler Rod | Stats/progress bonuses only. | Either | yes |
| **Apollo's Sunshot** | Charge meter above the bar fills while holding; clicking at full charge with the fish in the bar gives a bonus. Custom UI. | Any colour | untested |
| Arctic Rod | Stats/progress bonuses only. | Either | yes |
| Artisan Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Astraeus Serenade** | Stars fall during Starfall. Custom UI. | Any colour | untested |
| Astral Rod | Stats/progress bonuses only. | Either | yes |
| **Astralhook Rod** | Stars fall on the fish. Bar itself unchanged. | Either | likely |
| Auric Rod | Stats/progress bonuses only. | Either | yes |
| Aurora Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Avalanche Rod | Stats/progress bonuses only. | Either | yes |
| **Axe of Rhoads** | Custom reel UI; ability is stats or bonuses only. Removed from the game. | Any colour | untested |
| Azure Of Lagoon | Slashes hit the fish now and then (brief effect). | Either | yes |
| Bat Whisperer Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Beach Ball Rod** | A beach ball bounces on the bar. Custom UI. | Any colour | untested |
| **Bellona's Waraxe** | Every cast hooks 2 fish and runs two reel minigames at once. Orange slashes. | Either | untested |
| **Birthday Candle Rod** | A cake drops; a burn makes the fish move erratically. Bar itself unchanged. | Either | likely |
| **Black Fairy** | Its own reel UI (a black guitar) and Soul Judgement, a timed right click that the macro makes. Read by its own reader (above). | Either (not used) | likely (checked on recordings) |
| **Blade Of Glorp** | Laser strikes after warning pulses and briefly shrinks the bar. Custom UI. | Any colour | untested |
| Blazebringer Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Bloomspire | Stats/progress bonuses only. | Either | yes |
| Bloomspire: Blooming Splendor | Slashes hit the fish now and then (brief effect). | Either | yes |
| Bloomspire: Slumbering Elegance | Slashes hit the fish now and then (brief effect). | Either | yes |
| Bloomspire: Twisted Toxins | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| **Boglin Branch** | Traps drop on the track and block the fish. Custom UI. | Any colour | untested |
| Bone Blade | Slashes hit the fish now and then (brief effect). Narrow bar (Control -0.2); still found with Control-lowering enchants. | Either | yes |
| Boreal Rod | Stats/progress bonuses only. | Either | yes |
| **Breeze Caster** | The whole minigame shakes all the time; bar moves 80% faster; fish drifts toward the bar. | Either | untested |
| Brick Built Rod | Stats/progress bonuses only. | Either | yes |
| Brick Rod | Stats/progress bonuses only. Wide bar (Control 0.35). | Either | yes |
| Brine-Infused Rod | Stats/progress bonuses only. | Either | yes |
| Brother's Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Buddy Bond Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Bunnybloom Caster | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Candy Cane Rod | Stats/progress bonuses only. | Either | yes |
| **Candy Cane-Clobber** | An axe slams the fish; after 3 slams it breaks into fragments to collect and Control drops by 0.2. | Either | likely |
| Carbon Rod | Stats only. | Either | yes |
| Carrot Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Castbound** | Bar shrinks during a perfect catch (Control down to -0.15). Slashes. Custom UI. | Any colour | likely |
| Celestial Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Cerebra** | Slashes; start progress bonus. Custom UI. | Any colour | untested |
| Cerulean Fang Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| Challenger's Rod | Stats/progress bonuses only. | Either | yes |
| Champions Rod | Stats/progress bonuses only. | Either | yes |
| **Chasm-Stalker** | Whirlpools appear on the track and pull the fish; Control drops while on them. Custom UI. | Any colour | untested |
| **Cheeto Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Christmas Tree Rod | Stats/progress bonuses only. | Either | yes |
| **Chrysalis** | An eye may appear at the start and grab a bonus fish. Custom UI. | Any colour | untested |
| **Cinder Block Rod** | Control 0.7: the bar fills the whole track. Handled since the end-marker fix; not tested in game. | Either | likely |
| Cinderstring | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Clickbait Caster | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Clover Rod | Stats/progress bonuses only. | Either | yes |
| Cookie Caster | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Coral Rod | Stats/progress bonuses only. | Either | yes |
| **Cornucopia Rod** | Food drops on the fish. Bar itself unchanged. | Either | likely |
| **Creamsicle Rod** | Fish freezes on the bar after 8 s; less bar friction. Custom UI. | Any colour | untested |
| Crew Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Crimsonwrath | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Crowbar** | A crowbar strikes the fish 3 times at the start. Custom UI. | Any colour | untested |
| **Cryolash** | Icicles fall on the fish. Bar itself unchanged. | Either | likely |
| Crystalized Rod | Stats/progress bonuses only. | Either | yes |
| **Cupid's Bow** | Charge meter above the bar; release above 80% for a bonus. Custom UI. | Any colour | untested |
| **Cupid's Embrace** | Progress speed fades over time. Custom UI. | Any colour | untested |
| **Cusk Purger** | Slashes; the fish sometimes follows the bar. Bar itself unchanged. | Either | likely |
| **D.R.E.D.** | Often two fish on the track (one from 'another dimension'); keeping both in the bar is best. Custom UI. | Any colour | untested |
| **Darkheart** | Darkness meter from slashes. Custom UI. | Any colour | untested |
| **Dave Rod** | Control 0.7: the bar fills the whole track (handled since the end-marker fix; not tested in game). Always catches a Rock. | Either | likely |
| Daybreaker Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Dead Man's Rod** | Tentacles strike the fish above 50% progress. Bar itself unchanged. | Either | likely |
| Decayed Rod | Stats/progress bonuses only. | Either | yes |
| Demon-Slayer | Stats/progress bonuses only. | Either | yes |
| Depthseeker Rod | Stats/progress bonuses only. | Either | yes |
| Destiny Rod | Stats/progress bonuses only. | Either | yes |
| **Doomsekkar Rod** | Pumpkin bombs are placed on the track. Custom UI. | Any colour | untested |
| **Dreambreaker** | After 40% progress the screen edges dim and the hold/release input is flipped. Night: fast black slashes. | Either | no |
| Dusekkar Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Duskwire** | Control is capped at -0.15 (about a 15% bar). Custom UI. | Any colour | untested |
| **Dutchman's Rod** | Optional Special Action key launches stored fish. Custom UI. | Any colour | untested |
| **Eardrum** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Egg Rod | Stats/progress bonuses only. | Either | yes |
| Eidolon Rod | At 70% progress it jumps to 100% and widens the bar to full. | Either | yes |
| Elder Mossripper | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Eldritch Rod** | Slashes and thorn effects that stun the fish. Custom UI. | Any colour | untested |
| Electric Guitar | Stats/progress bonuses only. | Either | yes |
| Ethereal Prism Rod | Stats/progress bonuses only. | Either | yes |
| Event Horizon Rod | Stats/progress bonuses only. | Either | yes |
| **Evil Pitchfork** | Slashes. Custom UI. | Any colour | untested |
| **Experimental Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| **Fabulous Rod** | Frequent slashes; every 3 slashes the bar widens for a moment (+0.2 Control). Custom UI. | Any colour | untested |
| **Fallen Divinity** | Angel mode: feathers fall across the bar. Devil mode: the fish freezes every 8 s. | Either | likely |
| Fallen Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Fallen Snowblade | Abilities are stat, mutation or extra-fish effects only. Wide bar (Control 0.39). | Either | yes |
| Fang of the Eclipse | Stats only, but after an Eclipse its effect lowers Control by 0.35 (about a 10% bar). | Either | yes |
| **Fangsplitter** | Bats shrink the bar (down to about 22%). Custom UI. | Any colour | untested |
| Fast Rod | Stats only. | Either | yes |
| Firefly Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Firework Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Fischer's Rod | Stats only. | Either | yes |
| Fischmas Rod | Stats only. | Either | yes |
| Fish Photographer | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Fixer's Rod | Stats/progress bonuses only. | Either | yes |
| Flimsy Rod | Stats only. | Either | yes |
| **Floatie Rod** | The bar floats upward while the fish is inside it and sinks when it isn't. Custom UI. | Any colour | no |
| Fortune Rod | Stats only. | Either | yes |
| **Free Spirit Rod** | Gemstones fall at the start; slashes. Bar itself unchanged. | Either | likely |
| Friendly Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Frog Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Frost Warden Rod | Stats only. | Either | yes |
| **Frostbane Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Frostfire Rod | Stats only. | Either | yes |
| **Fruitline** | Fruit drops every 0.45 s on the minigame; bar is 0.8x size. | Either | likely |
| Fungal Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Gardenkeeper Rod | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| Gemstone Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Gift Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Gingerbread Rod | Stats/progress bonuses only. | Either | yes |
| Great Dreamer Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Great Rod of Oscar | Stats/progress bonuses only. | Either | yes |
| **Hades' Soul-Scythe** | Swarms of green wisps strike the fish. Bar itself unchanged. | Either | likely |
| **Halibut Harpoon** | Harpoons land where a "!" bubble shows (they count if the bar covers both the fish and that spot); Q toggles a harpoon gun outside the reel. Custom UI with its own reader (above). | Either | likely |
| **Hammyshork** | A shark bites the fish and pulls it to the middle of the bar. Custom UI. | Any colour | untested |
| Haunted Rod | Stats/progress bonuses only. | Either | yes |
| Heaven's Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Ice Warpers Rod | Stats/progress bonuses only. | Either | yes |
| **Igneous Rupturer** | Rocks fall on the fish. Bar itself unchanged. | Either | likely |
| **Jack-o-Blazer** | Jack-o-lanterns fall every second. Bar itself unchanged. | Either | likely |
| **Jinglestar Rod** | A bell above the bar is rung by your clicks with timing (optional bonus). | Either | likely |
| Katana Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| Kings Rod | Stats/progress bonuses only. | Either | yes |
| Kraken Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Krampus's Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Krampus-Kutter** | Random Control (+-0.2) per cast; mystery presents on the track; green slashes. | Either | likely |
| **Lemonade Serenade** | Holding the mouse squeezes (shrinks) the bar; drops rain down on release. Custom UI. | Any colour | untested |
| Leprechaun Line | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Leviathan's Fang Rod | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| **Liberty-Line** | Fireworks drop on the bar. Custom UI. | Any colour | untested |
| Lobster Rod | Stats/progress bonuses only. | Either | yes |
| Long Rod | Stats only. | Either | yes |
| Lucid Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Lucky Rod | Stats only. | Either | yes |
| **Lullaby** | Metronome: click while the needle is on a coloured part; the parts depend on the mode. Moonlight rays fling the fish to the centre. Custom UI. Tick **Lullaby rod** (above). | Not used | likely (checked on a recording) |
| Luminescent Oath | During a perfect catch the bar shrinks to ~15% and turns white -> lavender -> blue -> deep blue. Navy slashes. Custom UI. | Any colour | yes (tested) |
| Luminous Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Maelstrom** | Charge meter above the bar; release above 80% for a bonus. Custom UI. | Any colour | untested |
| Magma Rod | Stats/progress bonuses only. | Either | yes |
| Magnet Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Marrow Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Masterline Rod** | Light rays blast the fish every 1-3 s. Custom UI. | Any colour | untested |
| Merchant Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Merlin's Staff** | With the fish in the bar, the bar shrinks to 10% (Control -0.2), then resets. | Either | likely |
| **Meteoric Rod** | Meteors fall onto the minigame. Custom UI. | Any colour | untested |
| Microphone Rod | Stats/progress bonuses only. | Either | yes |
| Midas Rod | Stats/progress bonuses only. | Either | yes |
| **MiguRod** | Slashes cut the bar; an optional counter-attack key (Shift by default). Custom UI. | Any colour | likely |
| **Milk Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Mission Specialist's Rod | Stats/progress bonuses only. | Either | yes |
| Moonlit Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Mythical Rod | Stats/progress bonuses only. | Either | yes |
| **Nates Blade** | Control grows by 0.045 every 0.6 s, so a long reel ends with a full-width bar (handled). Slashes. Custom UI (older UI drew the bar as Jake the Dog). | Any colour | untested |
| Necrotic Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Nevermoor** | Icicles drop onto the bar. Custom UI. | Any colour | untested |
| New Years Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Nico's Yarncaster** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| **NilCaster** | Random Control per cast, as low as about -0.25 (a ~5% bar, which is handled). Custom UI. | Any colour | untested |
| No-Life Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Noctone** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Nocturnal Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Noiseform** | Zones appear; the bar must sit in the right one when a beam hits. 4 wrong zones end the reel. Arrows fall. Custom UI. | Any colour | untested |
| North Pole | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| North-Star Rod | Stats only. | Either | yes |
| **Northstar Line** | Shining stars fall on the fish. Bar itself unchanged. | Either | likely |
| **Nutcracker Caster** | Bites the fish every 8 s; if the bar is on the fish, the bar shrinks by 25% instead. Custom UI. | Any colour | untested |
| **Olympian Godbreaker** | Pulls the fish to the bar; meteor showers; a cry lowers Control by 0.15. | Either | likely |
| **Omniscient Spinecaster** | A crow pulls the fish into the bar; small slashes. Custom UI. | Any colour | untested |
| **Onirifalx** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| **Oppressor** | Projectiles must be parried with the Special Action key; a miss cuts Control, progress and stuns the bar for 2 s. Slashes. Custom UI. | Any colour | untested |
| Original No-Life Rod | Stats/progress bonuses only. | Either | yes |
| Paintbrush | Stats/progress bonuses only. | Either | yes |
| Paleontologist's Rod | Stats/progress bonuses only. | Either | yes |
| Paper Fan Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Part** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Patriot Rod | Stats/progress bonuses only. | Either | yes |
| Pen Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| Peppermint Rod | Stats/progress bonuses only. | Either | yes |
| Phoenix Rod | Stats/progress bonuses only. | Either | yes |
| **Pinion's Aria** | Its own reel UI: light track, glowing bar that fades while the fish is outside it, fish stick with a feather. Notes fall across the bar (catch them); misses and slashes lower Control; bar moves 2x faster. Read by its own reader, which also fetches the notes (above). | Either (not used) | likely (checked on recordings) |
| Plaguereaver | Slashes hit the fish now and then (brief effect). Wide bar (Control 0.4). | Either | yes |
| Plastic Rod | Stats only. | Either | yes |
| **Polaris Serenade** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| **Pool Noodle Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| Popsicle Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Poseidon Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Poseidon's Lance** | Middle of the bar is highlighted; waves hit the fish; Q toggles a spear outside the reel. Custom UI. | Any colour | untested |
| **Precision Rod** | Bar moves 40% faster off the fish and 40% slower on it. | Either | likely |
| **Rainbow Cluster Rod** | Custom reel UI; ability is stats or bonuses only. | Any colour | untested |
| **Random Rod** | Random Control (+-0.3) per cast; mystery boxes on the track. Custom UI. | Any colour | untested |
| Rapid Rod | Stats only. | Either | yes |
| **Record Breaker** | A timing check every 10 s needs the Special Action key (Shift); a miss costs progress and bar speed. Custom UI. | Any colour | untested |
| Reinforced Rod | Stats only. | Either | yes |
| Relic Rod | Stats only. | Either | yes |
| **Remembrance** | Two fish on the track: a white one to keep in the bar and a dark one that drains progress. Custom UI. | Any colour | no |
| **Requiem** | Each press and release with the fish in the bar gives progress, but pressing too fast snaps the line. Custom UI. | Any colour | untested |
| Resourceful Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Riptide Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rod of the Cosmos | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rod Of The Depths | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rod Of The Eternal King | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rod Of The Exalted One | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rod Of The Forgotten Fang | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Rod of the Singularity** | Bar starts at a random spot; bar speed changes with the fish in/out. Custom UI. | Any colour | untested |
| Rod Of The Zenith | Stats/progress bonuses only. | Either | yes |
| Rod Of Time | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Rose Rend | Stats/progress bonuses only. | Either | yes |
| Rose Rod | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| **Ruinous Oath** | Like Luminescent Oath: bar shrinks during a perfect catch, recoloured bar, dark red slashes. | Any colour | likely |
| **Sand Castle Caster** | Charge meter above the bar fills while holding; full charge freezes the fish. Custom UI. | Any colour | untested |
| **Sanguine Spire** | Slashes. Custom UI. | Any colour | untested |
| **Santa's Miracle Rod** | Presents fall across the bar. Bar itself unchanged. | Either | likely |
| **Santa's Wishkeeper** | Holding the mouse squeezes (shrinks) the bar; presents rain down on release. Custom UI. | Any colour | untested |
| Scalding Hook | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Scarlet Ravager | Stats/progress bonuses only. | Either | yes |
| Scarlet Spincaster Rod | Stats/progress bonuses only. Narrow bar (Control -0.2); still found with Control-lowering enchants. | Either | yes |
| Scavenger Rod | Stats/progress bonuses only. | Either | yes |
| Scurvy Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Seasons Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Seraphic Rod | Stats/progress bonuses only. | Either | yes |
| Shady Rod | Stats/progress bonuses only. | Either | yes |
| Shamrock Rod | Stats/progress bonuses only. | Either | yes |
| **Silly Fun Happy Rod** | Each reel gets a gag mode: spinning bar, bar jumping around, Control -0.29 (tiny bar), fake popups or a jumpscare. Progress drops fast off the fish. Custom UI. | Any colour | no |
| Smurf Rod | Stats/progress bonuses only. | Either | yes |
| **Snowman Rod** | Charge meter above the bar fills while holding; full charge freezes the fish. Custom UI. | Any colour | untested |
| SOULREAPER | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| **Soulseamed Felina** | 9 pink stitches lie across the bar and snap; covering a snapped one repairs it. A mini Felina is drawn on the minigame. Control locked at 0. Custom UI. | White only (try first) | untested |
| Sovereign Doombringer | Stats/progress bonuses only. | Either | yes |
| **Spirit of the Forest** | Slashes once all spirits are maxed. Bar itself unchanged. | Either | likely |
| Spiritbinder | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Splitbranch Twig** | After the hook, a 2-fish choice is shown for 5 s before the reel. | Either | untested |
| Spooky Rod | Stats/progress bonuses only. | Either | yes |
| **Starshell Rod** | Shells fall; a wave sweeps along the top of the bar and pushes the fish. Custom UI. | Any colour | untested |
| **Steady Rod** | Shake buttons are twice as big and count double. | Either | likely |
| Steampunk Rod | Slashes. Kinetic meter is released with both mouse buttons, outside the reel (optional). | Either | yes |
| **Stellarwave Melody** | Zodiac signs shown above and on the bar to pick in order (optional bonus). Custom UI. | Any colour | untested |
| Stone Hammer | Control 0.5: very wide bar (80%); full width with enchants is handled too. | Either | yes |
| **Stone Rod** | Bar moves 30% slower. | Either | likely |
| Summit Rod | Stats/progress bonuses only. | Either | yes |
| Sunken Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Superstar Rod | Stats only. | Either | yes |
| Sweet-Stinger | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| **Sword of Darkness** | Slashes. Custom UI. | Any colour | untested |
| **Sword of Light** | Frequent slashes. Custom UI. | Any colour | untested |
| Tempest Rod | Stats/progress bonuses only. | Either | yes |
| Terrotrapper | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| Test Rod | Stats/progress bonuses only. | Either | yes |
| **Thalassar's Ruin** | Very frequent small slashes. Custom UI. | Any colour | untested |
| The Boom Ball | Control 0.5: very wide bar (80%); full width with enchants is handled too. | Either | yes |
| The Lost Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Tidal Wave Rod | Stats/progress bonuses only. | Either | yes |
| **Tidemourner** | A hammer slams the fish after 5 s in the bar. Bar itself unchanged. | Either | likely |
| **Tiki Rod** | A tiki mask sits in the middle of the minigame. Custom UI. | Any colour | untested |
| Titanium Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| Toxic Spire Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Toxinburst Rod** | Poison bursts hit the fish. Bar itself unchanged. | Either | likely |
| Training Rod | Stats only. | Either | yes |
| **Tranquility Rod** | Replaces the reel with a 4-lane falling-notes rhythm game played on keys. | - | no |
| Treasure Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Trident Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| **Tryhard Rod** | Control -0.37: the bar is a sliver (about 1% of the track). The macro now recognises it, but in the simulator it rarely keeps the fish inside, so most catches will likely fail. Custom UI. | Any colour | untested |
| **Turkey-Leg Line** | Autumn leaves fall on the minigame to collect. | Either | likely |
| Upside-Down Rod | Stats/progress bonuses only. | Either | yes |
| **Verdant Oath** | At the start the bar splits and a green bar opens in the middle with brown edges; touching the edges costs 20%. Custom UI. | Any colour | untested |
| Verdant Shear Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| View Smasher | Stats/progress bonuses only. | Either | yes |
| Vinefang Rod | Slashes hit the fish now and then (brief effect). Other abilities are stat, mutation or extra-fish effects. | Either | yes |
| Vineweaver Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Volcanic Rod | Stats/progress bonuses only. | Either | yes |
| Voyager Rod | Stats/progress bonuses only. | Either | yes |
| **Webweaver Rod** | Venom slows the fish. Custom UI. | Any colour | untested |
| Wicked Fang Rod | Slashes hit the fish now and then (brief effect). | Either | yes |
| Wildflower Rod | Stats/progress bonuses only. | Either | yes |
| Wind Elemental | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Wingkeeper** | Day: Control -0.1 and bar speed depends on direction to the fish. | Either | likely |
| **Wingripper** | Custom reel UI. Night: base Control -0.2 (10% bar) and direction-dependent bar speed. | Any colour | untested |
| Wisdom Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| **Xorcist** | Static meter above the bar; optional right-click to spend it; full meter bites the fish on its own. Custom UI. | Any colour | untested |
| Zeus Rod | Abilities are stat, mutation or extra-fish effects only. | Either | yes |
| Zeus's Thundermaul | Abilities are stat, mutation or extra-fish effects only. | Either | yes |

## Code changes that would help

Items 1 and 2 are done. The rest are suggestions.

1. **Full-width bar (done)**: the reel used to count as over when the bar covered 95%+ of the
   strip. Now the macro checks that the end markers are still on screen, and a full-width bar
   while they are means "the fish is always covered". Covers Cinder Block Rod, Dave Rod, Ancient
   Idol's full-bar phase, Nates Blade and high-Control enchant builds. Not yet tested in game.
2. **Tiny bar (done)**: auto-detect used to need a bar of 3% of the track and the reel reader
   1.5%. Both now accept about 1%. Tryhard Rod's bar is now seen, though a 1% bar is still very hard to keep the fish in. Not yet
   tested in game.
3. **Moving or shaking UI**: re-find the markers every few frames during the reel and move the
   watched strip with them, rather than fixing it at the start. Needed for Floatie Rod (bar
   rises) and Breeze Caster (UI shakes).
4. **Inverted input**: when the bar keeps moving the opposite way to the input for a short time,
   flip hold/release. Needed for Dreambreaker after 40%.
5. **Two fish**: tell the fish lines apart by colour (white vs dark) and size, and follow only
   the right one. Needed for Remembrance; would also help D.R.E.D.
6. **Two minigames**: find every marker pair, not just the best one. A choice of strategy is
   still needed, since both bars probably share the mouse. Needed for Bellona's Waraxe.
7. **Click rate limit**: a per-rod minimum time between mouse presses and releases. Needed
   for Requiem (rapid toggling snaps the line).
8. **Special Action key**: a per-rod option to press the key (Shift / right-click) when a
   check or parry is detected on screen. This needs new detectors for each rod's prompt
   (Record Breaker, Oppressor, Noiseform zones).
9. **Rod picker in the app**: a "Rod" drop-down that sets the bar mode and warns about rods in
   the "no" list.
10. **Tranquility Rod**: would need a separate 4-lane note reader and key presser. Not worth
    it; use another rod.
