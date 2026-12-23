-- Cars, stalls and crates a safe takes with it, and what they pay. Shared so the aiming marker
-- promises exactly what the server pays.
local Config = script.Parent.Parent.Config
local Game = require(Config.Game)
local Passes = require(script.Parent.Passes)

local Wreck = {}

-- Every prop a smash at position destroys: { {Prop, Position}, ... }
function Wreck.Near(props, position)
	local found = {}
	for _, prop in props:GetChildren() do
		local middle = prop:GetBoundingBox().Position
		if (middle - position).Magnitude < Game.SmashRadius then
			table.insert(found, { Prop = prop, Position = middle })
		end
	end
	return found
end

-- What one of them pays
function Wreck.Cash(luck, player)
	return math.floor(Game.PropCash * luck * Passes.Multiplier(player, "Cash"))
end

return Wreck
