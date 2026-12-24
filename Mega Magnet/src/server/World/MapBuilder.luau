-- The gray-block test map. Buildings are what the ball can crash into.
local Config = require(game:GetService("ReplicatedStorage").Shared.Config)

local MapBuilder = {}

local function block(parent, name, size, position, shade)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.Position = position
	part.Color = Color3.fromRGB(shade, shade, shade)
	part.Material = Enum.Material.SmoothPlastic
	part.TopSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function folder(name, parent)
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

-- x, z, width, depth, height
local BUILDINGS = {
	{ -170, 90, 30, 30, 30 }, { -60, 80, 24, 40, 24 }, { 50, 95, 40, 24, 36 }, { 165, 85, 28, 28, 28 },
	{ -110, -10, 36, 36, 42 }, { 10, 0, 30, 30, 20 }, { 115, -20, 24, 50, 40 },
	{ -185, -110, 44, 26, 34 }, { -35, -105, 26, 26, 46 }, { 80, -120, 50, 30, 30 }, { 190, -100, 30, 30, 44 },
}

function MapBuilder.Build()
	local map = folder("Map", nil)
	local size = Config.HalfSize * 2 + 40
	block(map, "Ground", Vector3.new(size, 4, size), Vector3.new(0, -2, 0), 110)

	local buildings = folder("Buildings", map)
	for _, b in BUILDINGS do
		block(buildings, "Building", Vector3.new(b[3], b[5], b[4]), Vector3.new(b[1], b[5] / 2, b[2]), 165)
	end

	local yards = folder("Yards", map)
	for i, x in Config.Yards do
		local pad = block(yards, "Yard" .. i, Vector3.new(0.4, Config.YardRadius * 2, Config.YardRadius * 2), Vector3.new(x, 0.2, Config.YardZ), 200)
		pad.Shape = Enum.PartType.Cylinder
		pad.Orientation = Vector3.new(0, 0, 90)
	end
	return map
end

return MapBuilder
