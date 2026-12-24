-- Rebirth upgrades and points, on either side: everything is read from player attributes.
local Config = require(script.Parent.Parent.Config.Perks)

local Perks = {}

function Perks.Level(player, id)
	return player:GetAttribute(id) or 0
end

-- What the levels of one perk add up to, for perks with an Each
function Perks.Bonus(player, id)
	return Perks.Level(player, id) * Config[id].Each
end

-- Rebirths not spent yet
function Perks.Points(player)
	local points = player:GetAttribute("Rebirths") or 0
	for _, id in Config.Order do
		points -= Perks.Level(player, id) * Config[id].Cost
	end
	return points
end

return Perks
