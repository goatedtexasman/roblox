--[[
	Game passes sold for Robux.
	Id is the pass id from Creator Hub > Monetization > Passes. While it is 0 the pass is not for
	sale in the live game; in Studio, buying it is free and pretend, for testing.
	Price only shows while Id is 0. After that the shop shows the real price from Roblox.
	ChangesOdds: a paid random item under Roblox's rules. It is hidden, and does nothing, for
	players who may not have those, and can only be bought from the odds page.
]]
return {
	Order = { "Cash", "Luck", "Vip" },
	Cash = { Id = 0, Price = 199, Name = "2x Cash", Line = "Everything pays double", Multiplier = 2 },
	Luck = { Id = 0, Price = 249, Name = "2x Luck", Line = "Every safe you drop", Multiplier = 2, ChangesOdds = true },
	Vip = { Id = 0, Price = 299, Name = "VIP", Line = "Gold pan and sign, chat tag, 2x away cash", AwayMultiplier = 2 },
}
