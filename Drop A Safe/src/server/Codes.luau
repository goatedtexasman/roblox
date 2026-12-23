--[[
	Promo codes, typed in the shop under CODES. Kept on the server so nobody can read them out of the game.
	  Cash = what it pays, once per player. Capital letters only here; players can type either.
	  Off = true ends a code: it stops working and says so. Don't delete old ones, or they look like typos.
	Give each video, post or creator its own code: Creator Hub then shows how many players each one
	brought (docs/PUBLISHING.md). Keep them small: all of these together save about half a minute before
	the first rebirth (node tools/simulate.js --quick --gift 1500).
]]
return {
	TOILET = { Cash = 250 },
	SOCK = { Cash = 250 },
	ROBBED = { Cash = 250 },
	SPLAT = { Cash = 250 },
	GRANDPA = { Cash = 250 },
	VOID = { Cash = 250 },
}
