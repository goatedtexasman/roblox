-- Map.Ground: everything loot can land on. Flat and walkable only. Paint goes in Scenery.
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local GroundBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material

-- Flat disc lying on the ground, top surface at y
local function disc(parent, name, radius, y, color)
	return Kit.Solid(Kit.Cylinder(parent, name, 1, radius * 2, CFrame.new(0, y - 0.5, 0), color))
end

function GroundBuilder.Build(map)
	local ground = Kit.Folder("Ground", map)
	Kit.Solid(Kit.Block(ground, "Grass", Vector3.new(700, 20, 700), CFrame.new(0, -10, 0), C(110, 205, 80), M.Grass))
	disc(ground, "Curb", World.PlazaRadius + 3, 0.3, C(120, 130, 155))
	disc(ground, "Plaza", World.PlazaRadius, 0.4, C(238, 222, 190))
	disc(ground, "Bullseye1", 90, 0.5, C(240, 75, 75))
	disc(ground, "Bullseye2", 66, 0.6, C(250, 250, 250))
	disc(ground, "Bullseye3", 44, 0.66, C(240, 75, 75))

	-- One path per base, from the plaza to its front edge
	local from, to = World.PlazaRadius - 2, World.PlotRadius - World.PlotSize.Z / 2 + 0.5
	for i = 1, World.PlotCount do
		local angle = Kit.PlotAngle(i)
		local middle = (from + to) / 2
		Kit.Solid(Kit.Block(ground, "Path", Vector3.new(14, 1, to - from),
			CFrame.Angles(0, angle, 0) * CFrame.new(0, -0.15, middle), C(245, 210, 140)))
	end
end

return GroundBuilder
