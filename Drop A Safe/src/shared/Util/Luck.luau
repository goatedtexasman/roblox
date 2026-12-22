-- Luck and loot rolls. Shared so the client can show the same numbers the server uses.
local Config = script.Parent.Parent.Config
local LootConfig = require(Config.Loot)
local Tower = require(Config.Tower)

local Luck = {}

function Luck.ForFall(studs)
	return 1 + math.max(studs, 0) * Tower.LuckPerStud
end

function Luck.Roll(luck, rng)
	for i = #LootConfig.Rarities, 1, -1 do
		local rarity = LootConfig.Rarities[i]
		if rng:NextNumber() * rarity.OneIn < luck or i == 1 then
			local pool = LootConfig.ByRarity[rarity.Id]
			return pool[rng:NextInteger(1, #pool)]
		end
	end
	error("unreachable")
end

return Luck
