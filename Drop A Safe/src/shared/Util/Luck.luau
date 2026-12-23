-- Luck and loot rolls. Shared so the client can show the same numbers the server uses.
local Config = script.Parent.Parent.Config
local LootConfig = require(Config.Loot)
local Tower = require(Config.Tower)
local Passes = require(script.Parent.Passes)

local Luck = {}

function Luck.ForFall(studs)
	return 1 + math.max(studs, 0) * Tower.LuckPerStud
end

-- Lucky Minute and the 2x Luck pass. player is nil for airdrops.
function Luck.Boosts(player)
	return (workspace:GetAttribute("LuckMultiplier") or 1) * (if player then Passes.Multiplier(player, "Luck") else 1)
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

-- The odds of Roll, from 0 to 1, by rarity id. Every item of a rarity is equally likely.
-- The shop shows these to people paying for luck, so they must always match Roll.
function Luck.Chances(luck)
	local chances = {}
	local left = 1
	for i = #LootConfig.Rarities, 1, -1 do
		local rarity = LootConfig.Rarities[i]
		local chance = if i == 1 then left else left * math.min(1, luck / rarity.OneIn)
		chances[rarity.Id] = chance
		left -= chance
	end
	return chances
end

return Luck
