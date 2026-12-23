--[[
	The VAULT tab: boxes opened in order for a few Robux each, every one a bit dearer than the last.
	The first is free. When all are open it is finished: it never resets and has no timer.
	Every reward is shown, with its price, before anything is bought. None is random and none is
	cash: selling cash would make every safe bought with it a paid random item under Roblox's rules.

	Id is the developer product id from Creator Hub > Monetization > Developer Products. Until every
	paid box has one, the vault is hidden in the live game; in Studio the boxes are free.
	Reward: Boost = minutes of 2x cash, which only run down while playing, or Pan = a look from Config/Pans.
]]
local Vault = {
	BoostMultiplier = 2, -- on top of the 2x Cash pass
	SpareBoost = 30, -- minutes given instead if someone pays for a pan they already have
	Boxes = {
		{ Price = 0, Boost = 5 },
		{ Id = 3750524199, Price = 7, Boost = 10 },
		{ Id = 3750524444, Price = 12, Pan = "Pizza" },
		{ Id = 3750524522, Price = 19, Boost = 25 },
		{ Id = 3750524612, Price = 29, Pan = "Ice" },
		{ Id = 3750524842, Price = 39, Boost = 60 },
		{ Id = 3750524971, Price = 59, Pan = "Lava" },
		{ Id = 3750525065, Price = 79, Boost = 120 },
		{ Id = 3750525180, Price = 99, Pan = "Void" },
	},
}

if require(script.Parent.Parent.Util.TestMode) then -- a test must never open Roblox's real purchase window
	for n = 2, #Vault.Boxes do
		Vault.Boxes[n].Id = 0
	end
end

return Vault
