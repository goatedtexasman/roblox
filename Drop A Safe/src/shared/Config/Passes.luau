--[[
	Game passes sold for Robux.
	Id is the pass id from Creator Hub > Monetization > Passes. While it is 0 the pass is not for
	sale in the live game; in Studio, buying it is free and pretend, for testing.
	Price only shows while Id is 0. After that the shop shows the real price from Roblox.
	ChangesOdds: a paid random item under Roblox's rules. It is hidden, and does nothing, for
	players who may not have those, and can only be bought from the odds page.
	Luck stays at 0 on purpose: its pass (2130073267) exists but is off sale, because Roblox always
	lists passes outside the game, where the odds are not shown. See docs/PUBLISHING.md.
	Shop is what the PASSES tab sells. Order is every pass, so it also has the pets in Config/Pets,
	as "Pet_" and their name there.
]]
local Passes = {
	Shop = { "Cash", "Luck", "Vip" },
	Cash = { Id = 2132437103, Price = 199, Name = "2x Cash", Line = "Everything pays double", Multiplier = 2 },
	Luck = { Id = 0, Price = 249, Name = "2x Luck", Line = "Every safe you drop", Multiplier = 2, ChangesOdds = true },
	Vip = { Id = 2132485551, Price = 299, Name = "VIP", Line = "Gold pan and sign, chat tag, 2x cash while offline", AwayMultiplier = 2 },
}

Passes.Order = table.clone(Passes.Shop)
local pets = script.Parent:FindFirstChild("Pets")
if pets then
	pets = require(pets)
	for _, name in pets.Order do
		Passes["Pet_" .. name] = pets[name]
		table.insert(Passes.Order, "Pet_" .. name)
	end
end

if require(script.Parent.Parent.Util.TestMode) then -- a test must never open Roblox's real purchase window
	for _, id in Passes.Order do
		Passes[id].Id = 0
	end
end

return Passes
