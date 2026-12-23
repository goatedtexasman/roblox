-- Which game passes a player has. The server's PassService keeps one attribute per pass on the
-- player: "Owned", "ForSale", or nothing when this player can't have it.
local Config = require(script.Parent.Parent.Config.Passes)
local Vault = require(script.Parent.Parent.Config.Vault)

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

-- The timed 2x cash from the vault
function Passes.CashBoost(player)
	return if (player:GetAttribute("CashBoost") or 0) > 0 then Vault.BoostMultiplier else 1
end

-- "Cash" also counts the timed boost
function Passes.Multiplier(player, id)
	return (if Passes.Has(player, id) then Config[id].Multiplier else 1) * (if id == "Cash" then Passes.CashBoost(player) else 1)
end

return Passes
