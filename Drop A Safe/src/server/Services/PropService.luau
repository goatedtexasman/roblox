-- Cars, stalls and crates around the plaza. A smash wrecks the ones nearby; they come back later.
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Wreck = require(Shared.Util.Wreck)
local map = require(script.Parent.Parent.World.Map)

local PropService = {}

-- Returns the positions of everything wrecked, for the client's debris
function PropService.Smash(position)
	local wrecked = {}
	for _, near in Wreck.Near(map.Props, position) do
		table.insert(wrecked, near.Position)
		near.Prop.Parent = nil
		task.delay(Game.PropRespawnSeconds, function()
			near.Prop.Parent = map.Props
		end)
	end
	return wrecked
end

return PropService
