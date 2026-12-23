--[[
	Builds the whole map in code. Returns the Map folder. Each area has its own module next to
	this one; Kit holds the shared helpers.
	Services find things by name and attribute, so pieces can be restyled as long as these stay:
	  Map.Tower.Floor<n>, Map.Tower.Lift<n> (n = floor it starts from, 0 = ground)
	  Map.Yard.<SafeId>                      Map.Plots.Plot<n> (Pad, Slot1..10, Spawn, LockPad, Shield, Sign)
	  Map.Leaderboard.Board (see LeaderboardBuilder)
	  Map.Props.<model>                      Map.Ground (parts loot can land on)
	Everything else (Map.Scenery and every Decor folder) is only for looks.
]]
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
-- By full path, because tools/studio.js runs a clone of this module that has no parent
local Modules = game:GetService("ServerScriptService").Server.World
local Kit = require(Modules.Kit)
local TowerBuilder = require(Modules.TowerBuilder)

local MapBuilder = {}
MapBuilder.LiftX = TowerBuilder.LiftX

function MapBuilder.Build()
	local map = Kit.Folder("Map", nil)
	map:SetAttribute("Version", World.Version)
	require(Modules.GroundBuilder).Build(map)
	TowerBuilder.Build(map)
	require(Modules.YardBuilder).Build(map)
	require(Modules.LeaderboardBuilder).Build(map)
	require(Modules.PlotBuilder).Build(map)
	require(Modules.PropBuilder).Build(map)
	require(Modules.SceneryBuilder).Build(map)
	require(Modules.LightingSetup).Apply(map)

	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "FallbackSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 0.4, 12)
	spawn.Position = Vector3.new(0, 0.7, 100)
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Color = Color3.fromRGB(60, 235, 255)
	spawn.Material = Enum.Material.SmoothPlastic
	spawn.Parent = map
	return map
end

return MapBuilder
