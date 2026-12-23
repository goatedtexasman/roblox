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
local ROUND, PINE = { "TreeRoundA", "TreeRoundB", "TreeRoundC" }, { "TreePineA", "TreePineB" }

local function around(angle, radius, y)
	return V(math.sin(angle) * radius, y or 0, math.cos(angle) * radius)
end

local function turned(position, rng)
	return CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
end

local function tree(parent, position, scale, kinds, rng)
	Kit.Piece(parent, kinds[rng:NextInteger(1, #kinds)], turned(position, rng), { Scale = scale })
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
			tree(scenery, position, rng:NextNumber(0.9, 1.6), if i % 3 == 0 then PINE else ROUND, rng)
		end
	end
	for _ = 1, 12 do
		local position = spot(10)
		if position then
			Kit.Piece(scenery, "Bush", turned(position, rng), { Scale = rng:NextNumber(0.7, 1.2) })
		end
	end
	for _ = 1, 10 do
		local position = spot(8)
		if position then
			Kit.Piece(scenery, "Rock", turned(position, rng), { Scale = rng:NextNumber(0.6, 1.3) })
		end
	end
	for _ = 1, 45 do
		local position = spot(6)
		if position then
			Kit.Piece(scenery, "Tuft", turned(position, rng), { Scale = rng:NextNumber(1, 1.8), NoShadow = true })
		end
	end
end

local function buildPlazaEdge(scenery)
	for i = 1, World.PlotCount do
		local angle = Kit.PlotAngle(i)
		-- A pair of lamps where each path meets the plaza
		for _, side in { -1, 1 } do
			Kit.Piece(scenery, "Lamp", CFrame.new(around(angle + side * 0.08, World.PlazaRadius + 5)))
		end
		-- Bench and flower bed half way to the next path
		local middle = around(angle + math.pi / World.PlotCount, World.PlazaRadius - 4, 0.4)
		Kit.Piece(scenery, "Bench", CFrame.lookAt(middle, V(0, 0.4, 0)))
	end
end

local function buildHorizon(scenery, rng)
	Kit.Block(scenery, "Meadow", V(2000, 4, 2000), CFrame.new(0, -5, 0), C(120, 205, 95), M.Grass)
	local greens = { C(125, 215, 90), C(100, 195, 85), C(145, 220, 95) }
	for i = 1, 20 do
		local radius = rng:NextNumber(62, 95)
		local centre = around(i / 20 * math.pi * 2, 355 + rng:NextNumber(-8, 18), -radius * 0.42)
		local hill = Kit.Hull(Kit.Ball(scenery, "Hill", radius * 2, CFrame.new(centre), greens[i % 3 + 1]), "Hill")
		hill.CastShadow = false
		Kit.Piece(scenery, "Hill", turned(centre, rng), { Scale = radius / 50, NoShadow = true })
		-- A tree on the slope that faces the plaza
		local offset = around(rng:NextNumber(0, 6), radius * 0.3)
		local height = math.sqrt(radius * radius - (radius * 0.3) ^ 2)
		tree(scenery, centre + offset + V(0, height, 0), rng:NextNumber(1.4, 2.2), if i % 2 == 0 then PINE else ROUND, rng)
	end
	for i = 1, 14 do
		local radius = rng:NextNumber(120, 200)
		Kit.Piece(scenery, "Mountain", turned(around(i / 14 * math.pi * 2 + 0.2, 640, -radius * 0.3), rng), { Scale = radius / 100, NoShadow = true })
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
		Kit.Piece(scenery, if i % 2 == 0 then "CloudA" else "CloudB", centre, { Scale = rng:NextNumber(1, 1.5), NoShadow = true })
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
