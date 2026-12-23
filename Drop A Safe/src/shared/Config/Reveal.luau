-- How long the loot stays a mystery after a safe smashes. The server keeps rivals off it for this
-- long, and the client plays the roll (Effects/LootRoll) and the camera (CutsceneController) to it.
-- rank is 1 for Common up to 7 for Secret.
local LootConfig = require(script.Parent.Loot)

local Reveal = {
	RollSeconds = 1.5, -- flickering between items
	RollPerRank = 0.15, -- rarer rolls run a little longer
	LaunchRank = 5, -- from Legendary up it shoots into the air and crashes back down
	LaunchSeconds = 1.5,
	RainbowRank = 6, -- from Mythic up it is a rainbow
	HoldSeconds = 1.1, -- looking at what you got
	HoldPerRank = 0.15,
}

function Reveal.Rank(rarityId)
	return table.find(LootConfig.Rarities, LootConfig.RarityById[rarityId]) or 1
end

function Reveal.Times(rarityId)
	local rank = Reveal.Rank(rarityId)
	return {
		Roll = Reveal.RollSeconds + Reveal.RollPerRank * rank,
		Launch = if rank >= Reveal.LaunchRank then Reveal.LaunchSeconds else 0,
		Hold = Reveal.HoldSeconds + Reveal.HoldPerRank * rank,
	}
end

return Reveal
