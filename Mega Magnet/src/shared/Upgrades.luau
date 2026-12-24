-- What cash buys. Price of the next level = base * growth ^ levels owned.
local function upgrade(id, name, about, max, base, growth)
	return { id = id, name = name, about = about, max = max, base = base, growth = growth }
end

return {
	upgrade("strength", "Magnet", "Lift bigger things, sooner", 7, 80, 2.4),
	upgrade("engine", "Engine", "Faster, even when loaded", 6, 60, 2.2),
	upgrade("steady", "Rope", "Less swinging", 5, 50, 2.2),
	upgrade("dealer", "Junk Dealer", "+20% cash per drop", 8, 120, 2.2),
	upgrade("grip", "Grip", "Lose less in a crash", 5, 70, 2.2),
}
