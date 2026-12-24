-- What cash buys and who sells it. Price of the next level = base * growth ^ levels owned.
local function upgrade(vendor, id, name, about, max, base, growth)
	return { vendor = vendor, id = id, name = name, about = about, max = max, base = base, growth = growth }
end

return {
	upgrade("mags", "strength", "Magnet", "Picks up bigger things", 7, 80, 2.4),
	upgrade("mechanic", "engine", "Engine", "Flies faster", 6, 60, 2.2),
	upgrade("mechanic", "winch", "Winch", "Carries weight better", 6, 60, 2.2),
	upgrade("mechanic", "steady", "Rope", "Swings less", 5, 50, 2.2),
	upgrade("mechanic", "grip", "Grip", "Loses less in a crash", 5, 70, 2.2),
	upgrade("uncle", "dealer", "Better Buyers", "+20% cash per load", 8, 120, 2.2),
}
