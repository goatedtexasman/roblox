-- Cars, stalls and crates around the plaza. A smash wrecks the ones nearby; they come back later.
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Wreck = require(Shared.Util.Wreck)
local map = require(script.Parent.Parent.World.Map)

local PropService = {}
local CLEAR = 28 -- studs around loot where nothing comes back: the drop cutscene is filmed there

local function lootNear(position)
	for _, model in workspace.GroundLoot:GetChildren() do
		if model.PrimaryPart and (model.PrimaryPart.Position - position).Magnitude < CLEAR then
			return true
		end
	end
	return false
end

-- Returns the positions of everything wrecked, for the client's debris
function PropService.Smash(position)
	local wrecked = {}
	for _, near in Wreck.Near(map.Props, position) do
		table.insert(wrecked, near.Position)
		near.Prop.Parent = nil
		task.delay(Game.PropRespawnSeconds, function()
			while lootNear(near.Position) do
				task.wait(1)
			end
			near.Prop.Parent = map.Props
		end)
	end
	return wrecked
end

return PropService
