--[[
	Upgrades sold for Robux on the PASSES tab.
	Id is the pass id from Creator Hub > Monetization > Passes. While it is 0 the pass is not for
	sale in the live game; in Studio, buying it is free and pretend, for testing.
	Price only shows while Id is 0. After that the shop shows the real price from Roblox.
	ChangesOdds: a paid random item under Roblox's rules. It is hidden, and does nothing, for
	players who may not have those, and can only be bought from the odds page.
	Kept: a developer product instead of a pass, bought once and saved by KeptService under this name.
	Luck is one because Roblox always sells passes outside the game too, where the odds are not shown.
	Its old pass (2130073267) must stay off sale.
]]
local Passes = {
	Order = { "Cash", "Luck", "Vip" },
	Cash = { Id = 2132437103, Price = 199, Name = "2x Cash", Line = "Everything pays double", Multiplier = 2 },
	Luck = { Id = 3750527694, Kept = "Kept_Luck", Price = 249, Name = "2x Luck", Line = "Every safe you drop", Multiplier = 2, ChangesOdds = true },
	Vip = { Id = 2132485551, Price = 299, Name = "VIP", Line = "Gold pan and sign, chat tag, 2x cash while offline", AwayMultiplier = 2 },
}

if require(script.Parent.Parent.Util.TestMode) then -- a test must never open Roblox's real purchase window
	for _, id in Passes.Order do
		Passes[id].Id = 0
	end
end

return Passes
