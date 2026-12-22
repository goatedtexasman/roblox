-- The tower in the middle. Floor heights drive both the map and the luck you get.
return {
	Heights = { 45, 90, 150, 225, 320, 440, 600 }, -- top of each floor, in studs
	Size = 56, -- floors are square and line up, so a drop always clears the ones below
	LiftOffset = 20, -- lifts alternate sides so every floor is a short walk with the safe

	ThrowForward = 30, -- studs per second when you press Drop
	ThrowUp = 10,
	MinSmashFall = 25, -- shorter falls just bounce; pick the safe up again
	LuckPerStud = 1 / 60, -- luck multiplier = 1 + fall * this
}
