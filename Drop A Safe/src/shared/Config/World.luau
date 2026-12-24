-- Map layout. Raise Version after changing this or MapBuilder so a stale saved map gets rebuilt.
return {
	Version = 7,
	PlotCount = 7, -- the last one is Grandpa's, the NPC base anyone can rob
	PlotRadius = 190,
	PlotSize = Vector3.new(62, 1, 46),
	PlazaRadius = 135,
	-- Left of the yard, facing players as they arrive. Turn is degrees.
	Leaderboard = { Position = Vector3.new(-42, 0.5, 78), Turn = 20, Rows = 6 },
	YardZ = 62, -- safe stands, on the +Z side of the tower
}
