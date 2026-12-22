-- Cars, stalls and crates around the plaza. A smash wrecks the ones nearby; they come back later.
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local map = require(script.Parent.Parent.World.Map)

local PropService = {}

-- Returns the positions of everything wrecked, for the client's debris
function PropService.Smash(position)
	local wrecked = {}
	for _, prop in map.Props:GetChildren() do
		local pivot = prop:GetBoundingBox().Position
		if (pivot - position).Magnitude < Game.SmashRadius then
			table.insert(wrecked, pivot)
			prop.Parent = nil
			task.delay(Game.PropRespawnSeconds, function()
				prop.Parent = map.Props
			end)
		end
	end
	return wrecked
end

return PropService
