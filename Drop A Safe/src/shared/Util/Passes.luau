-- Which game passes a player has. The server's PassService keeps one attribute per pass on the
-- player: "Owned", "ForSale", or nothing when this player can't have it.
local Config = require(script.Parent.Parent.Config.Passes)

local Passes = {}

function Passes.Attribute(id)
	return "Pass_" .. id
end

function Passes.State(player, id)
	return player:GetAttribute(Passes.Attribute(id))
end

function Passes.Has(player, id)
	return Passes.State(player, id) == "Owned"
end

function Passes.Multiplier(player, id)
	return if Passes.Has(player, id) then Config[id].Multiplier else 1
end

return Passes
