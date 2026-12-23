-- How long the loot stays a mystery after a safe smashes, act by act. The server marks the loot
-- with the moment it shows, and the client plays the opening (Effects/LootRoll) and the camera
-- (CutsceneController) to it. rank is 1 for Common up to 7 for Secret.
local LootConfig = require(script.Parent.Loot)

local Reveal = {
	LandSeconds = 0.6, -- the safe settles in its crater
	Hops = { 0, 0.35, 0.4, 0.55, 0.75, 0.95, 1.4 }, -- one thump for every rarity it climbs, up to that rank: quick at first
	TeaseSeconds = 0.8, -- rocking and cracking, about to go
	LaunchRank = 5, -- from Legendary up it shoots into the air and crashes back down
	LaunchSeconds = 1.5,
	FlickSeconds = 1, -- it bursts, glowing shapes flicker past, and the last one is the real loot
	RainbowRank = 6, -- from Mythic up it is a rainbow
	HoldSeconds = 2, -- the loot leaps at the camera, slams down and gets looked at
	HoldPerRank = 0.2,
}

function Reveal.Rank(rarityId)
	return table.find(LootConfig.Rarities, LootConfig.RarityById[rarityId]) or 1
end

-- Mystery is all of it up to the moment the loot shows
function Reveal.Times(rarityId)
	local rank = Reveal.Rank(rarityId)
	local climb = 0
	for i = 1, rank do
		climb += Reveal.Hops[i]
	end
	local launch = if rank >= Reveal.LaunchRank then Reveal.LaunchSeconds else 0
	return {
		Land = Reveal.LandSeconds, Climb = climb, Tease = Reveal.TeaseSeconds, Launch = launch, Flick = Reveal.FlickSeconds,
		Mystery = Reveal.LandSeconds + climb + Reveal.TeaseSeconds + launch + Reveal.FlickSeconds,
		Hold = Reveal.HoldSeconds + Reveal.HoldPerRank * rank,
	}
end

return Reveal
