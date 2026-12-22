-- Map.Scenery: everything outside the plaza. Trees, lamps, hills, clouds and the edge of the world.
-- A safe thrown off the top floor lands at most 120 studs from the middle, so nothing here is
-- closer than that, on the ground or in the air.
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local SceneryBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local TRUNK = C(150, 100, 60)
local LEAVES = { C(85, 200, 80), C(60, 180, 90), C(130, 215, 70) }
local FLOWERS = { C(255, 110, 160), C(255, 220, 80), WHITE, C(255, 140, 60), C(170, 120, 255) }

local function around(angle, radius, y)
	return V(math.sin(angle) * radius, y or 0, math.cos(angle) * radius)
end

local function tree(parent, position, scale, kind, rng)
	local frame = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
	local color = LEAVES[rng:NextInteger(1, #LEAVES)]
	Kit.Solid(Kit.Cylinder(parent, "Trunk", 9 * scale, 2.6 * scale, frame * CFrame.new(0, 4 * scale, 0), TRUNK))
	if kind == "Pine" then
		for i = 0, 2 do
			local layer = Kit.Cylinder(parent, "Pine", 4 * scale, (11 - i * 3.2) * scale, frame * CFrame.new(0, (8 + i * 4) * scale, 0), color:Lerp(C(20, 110, 90), 0.45 - i * 0.12))
			layer.CastShadow = true
		end
	else
		local crown = Kit.Ball(parent, "Leaves", 12 * scale, frame * CFrame.new(0, 12 * scale, 0), color)
		crown.CastShadow = true
		Kit.Ball(parent, "Leaves", 8 * scale, frame * CFrame.new(4.4 * scale, 10.4 * scale, 1.5 * scale), color:Lerp(C(30, 120, 60), 0.2))
		Kit.Ball(parent, "Leaves", 7.4 * scale, frame * CFrame.new(-3.6 * scale, 14 * scale, -1.6 * scale), color:Lerp(C(230, 255, 130), 0.25))
	end
end

-- Off the bases, their front gardens and the paths
local function isFree(position)
	for i = 1, World.PlotCount do
		local offset = Kit.PlotFrame(i):PointToObjectSpace(position)
		local halfWidth = if i == World.PlotCount then 56 else 43
		if math.abs(offset.X) < halfWidth and math.abs(offset.Z) < 36 then
			return false
		end
		if math.abs(offset.X) < 17 and offset.Z < 0 and offset.Z > -70 then
			return false
		end
	end
	return true
end

local function buildPlants(scenery, rng)
	local taken = {}
	local function spot(gap)
		for _ = 1, 40 do
			local position = around(rng:NextNumber(0, math.pi * 2), rng:NextNumber(150, 262))
			local free = isFree(position)
			for _, other in taken do
				if (other - position).Magnitude < gap then
					free = false
				end
			end
			if free then
				table.insert(taken, position)
				return position
			end
		end
		return nil
	end
	for i = 1, 38 do
		local position = spot(17)
		if position then
			tree(scenery, position, rng:NextNumber(0.9, 1.6), if i % 3 == 0 then "Pine" else "Round", rng)
		end
	end
	for _ = 1, 12 do
		local position = spot(10)
		if position then
			local size = rng:NextNumber(5, 8)
			Kit.Ball(scenery, "Bush", size, CFrame.new(position + V(0, size * 0.2, 0)), LEAVES[rng:NextInteger(1, #LEAVES)])
			Kit.Ball(scenery, "Bush", size * 0.7, CFrame.new(position + V(size * 0.55, size * 0.12, 1)), LEAVES[rng:NextInteger(1, #LEAVES)])
		end
	end
	for _ = 1, 10 do
		local position = spot(8)
		if position then
			local size = rng:NextNumber(4, 8)
			Kit.Solid(Kit.Ball(scenery, "Rock", size, CFrame.new(position + V(0, size * 0.1, 0)), C(165, 170, 185)))
		end
	end
end

local function buildPlazaEdge(scenery)
	for i = 1, World.PlotCount do
		local angle = Kit.PlotAngle(i)
		-- A pair of lamps where each path meets the plaza
		for _, side in { -1, 1 } do
			local lamp = CFrame.new(around(angle + side * 0.08, World.PlazaRadius + 5))
			Kit.Solid(Kit.Cylinder(scenery, "LampPost", 15, 1, lamp * CFrame.new(0, 7.5, 0), C(60, 70, 110)))
			Kit.Cylinder(scenery, "LampBase", 1.6, 2.6, lamp * CFrame.new(0, 0.8, 0), C(60, 70, 110))
			Kit.Ball(scenery, "Lamp", 3.4, lamp * CFrame.new(0, 16, 0), C(255, 240, 180), M.Neon)
		end
		-- Bench and flower bed half way to the next path
		local middle = around(angle + math.pi / World.PlotCount, World.PlazaRadius - 4, 0.4)
		local bench = CFrame.lookAt(middle, V(0, 0.4, 0))
		Kit.Solid(Kit.Block(scenery, "BenchSeat", V(9, 0.8, 2.6), bench * CFrame.new(0, 2, 0), C(200, 135, 75), M.WoodPlanks))
		Kit.Solid(Kit.Block(scenery, "BenchBack", V(9, 2.6, 0.7), bench * CFrame.new(0, 3.6, 1.4), C(200, 135, 75), M.WoodPlanks))
		Kit.Solid(Kit.Block(scenery, "BenchLegs", V(7, 1.7, 1.6), bench * CFrame.new(0, 0.8, 0), C(60, 70, 110)))
		for k = -1, 1 do
			Kit.Ball(scenery, "Flowers", 3.6, bench * CFrame.new(k * 4, 0.3, 11), FLOWERS[(k + 2 + i) % #FLOWERS + 1])
		end
	end
end

local function buildHorizon(scenery, rng)
	Kit.Block(scenery, "Meadow", V(2000, 4, 2000), CFrame.new(0, -5, 0), C(120, 205, 95), M.Grass)
	local greens = { C(125, 215, 90), C(100, 195, 85), C(145, 220, 95) }
	for i = 1, 20 do
		local radius = rng:NextNumber(62, 95)
		local centre = around(i / 20 * math.pi * 2, 355 + rng:NextNumber(-8, 18), -radius * 0.42)
		local hill = Kit.Solid(Kit.Ball(scenery, "Hill", radius * 2, CFrame.new(centre), greens[i % 3 + 1]))
		hill.CastShadow = false
		-- A tree on the slope that faces the plaza
		local offset = around(rng:NextNumber(0, 6), radius * 0.3)
		local height = math.sqrt(radius * radius - (radius * 0.3) ^ 2)
		tree(scenery, centre + offset + V(0, height, 0), rng:NextNumber(1.4, 2.2), if i % 2 == 0 then "Pine" else "Round", rng)
	end
	for i = 1, 14 do
		local radius = rng:NextNumber(120, 200)
		Kit.Ball(scenery, "Mountain", radius * 2, CFrame.new(around(i / 14 * math.pi * 2 + 0.2, 640, -radius * 0.3)), if i % 2 == 0 then C(110, 190, 150) else C(130, 200, 175))
	end
	-- Invisible walls at the edge of the grass
	for i = 0, 3 do
		local wall = Kit.Solid(Kit.Block(scenery, "Boundary", V(700, 400, 2), CFrame.Angles(0, i * math.pi / 2, 0) * CFrame.new(0, 200, 349), WHITE))
		wall.Transparency = 1
		wall.CastShadow = false
	end
end

local function buildClouds(scenery, rng)
	for i = 1, 12 do
		local centre = CFrame.new(around(i / 12 * math.pi * 2 + rng:NextNumber(-0.15, 0.15), rng:NextNumber(300, 520), rng:NextNumber(170, 520))) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
		local size = rng:NextNumber(36, 58)
		Kit.Ball(scenery, "Cloud", size, centre, WHITE)
		Kit.Ball(scenery, "Cloud", size * 0.75, centre * CFrame.new(size * 0.6, -size * 0.1, 0), WHITE)
		Kit.Ball(scenery, "Cloud", size * 0.68, centre * CFrame.new(-size * 0.6, -size * 0.13, size * 0.08), WHITE)
		Kit.Ball(scenery, "Cloud", size * 0.45, centre * CFrame.new(size * 1.05, -size * 0.22, 0), WHITE)
	end
end

function SceneryBuilder.Build(map)
	local scenery = Kit.Folder("Scenery", map)
	local rng = Random.new(23)
	buildPlants(scenery, rng)
	buildPlazaEdge(scenery)
	buildHorizon(scenery, rng)
	buildClouds(scenery, rng)
end

return SceneryBuilder
