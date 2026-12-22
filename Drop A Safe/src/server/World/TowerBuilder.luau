--[[
	Map.Tower: the crane-like tower, one theme per floor, a giant golden safe on top.
	Nothing may leave the 56 x 56 footprint, at any height, or it would catch falling safes
	(the only exception is the ground lift). On each floor keep clear: the outer 9 studs, the
	lifts and arrival spots at x = +-20, and everything below 14 studs near the edges.
	Floor decoration sits around (+-13, +-13) and is at most 3.5 studs in radius.
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Upgrades = require(Shared.Config.Upgrades)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local TowerBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local BLACK = C(35, 35, 45)
local YELLOW = C(255, 200, 40)
local GOLD = C(255, 190, 40)
local HALF = Tower.Size / 2

function TowerBuilder.LiftX(floor)
	return if floor % 2 == 0 then Tower.LiftOffset else -Tower.LiftOffset
end

-- cf is a point on the floor

local function cone(parent, cf)
	Kit.Block(parent, "ConeBase", V(2.4, 0.4, 2.4), cf * CFrame.new(0, 0.2, 0), C(235, 95, 25))
	Kit.Cylinder(parent, "Cone", 1.3, 1.9, cf * CFrame.new(0, 1, 0), C(255, 120, 30))
	Kit.Cylinder(parent, "Cone", 1, 1.4, cf * CFrame.new(0, 2.1, 0), WHITE)
	Kit.Cylinder(parent, "Cone", 1, 0.9, cf * CFrame.new(0, 3, 0), C(255, 120, 30))
end

local function barrel(parent, cf, color)
	Kit.Solid(Kit.Cylinder(parent, "Barrel", 4, 3, cf * CFrame.new(0, 2, 0), color))
	Kit.Cylinder(parent, "Band", 0.6, 3.15, cf * CFrame.new(0, 1.1, 0), WHITE)
	Kit.Cylinder(parent, "Band", 0.6, 3.15, cf * CFrame.new(0, 2.9, 0), WHITE)
end

local function construction(parent, cf, n)
	if n % 2 == 1 then
		barrel(parent, cf * CFrame.new(1.4, 0, 1), C(255, 120, 30))
		cone(parent, cf * CFrame.new(-1.8, 0, 1.2))
		cone(parent, cf * CFrame.new(-0.6, 0, -2))
	else
		Kit.Solid(Kit.Block(parent, "Pallet", V(6, 0.8, 5), cf * CFrame.new(0, 0.4, 0), C(190, 135, 75), M.WoodPlanks))
		for i, spot in { V(-1.5, 1.6, 0), V(0, 1.6, 0), V(1.5, 1.6, 0), V(-0.75, 2.9, 0), V(0.75, 2.9, 0) } do
			Kit.Wheel(parent, "Pipe", 5.5, 1.5, cf * CFrame.new(spot) * CFrame.Angles(0, math.pi / 2, 0), if i % 2 == 0 then C(90, 180, 255) else C(60, 150, 235))
		end
	end
end

local function candy(parent, cf, n)
	if n % 2 == 1 then
		-- Lollipop
		Kit.Solid(Kit.Cylinder(parent, "Stick", 7, 0.8, cf * CFrame.new(0, 3.5, 0), WHITE))
		local colors = { C(255, 75, 140), WHITE, C(255, 75, 140), C(255, 225, 80) }
		for i, color in colors do
			Kit.Wheel(parent, "Lolly", 1 + i * 0.12, 6.8 - i * 1.4, cf * CFrame.new(0, 8.4, 0) * CFrame.Angles(0, math.pi / 2, 0), color)
		end
		Kit.Ball(parent, "Gumdrop", 2.6, cf * CFrame.new(1.8, 0.6, 1.2), C(110, 225, 130))
		Kit.Ball(parent, "Gumdrop", 2.2, cf * CFrame.new(-1.7, 0.5, -1), C(255, 200, 60))
	else
		-- Candy cane
		for i = 1, 6 do
			Kit.Solid(Kit.Cylinder(parent, "Cane", 1.4, 1.5, cf * CFrame.new(-1.4, i * 1.4 - 0.7, 0), if i % 2 == 0 then WHITE else C(235, 50, 70)))
		end
		for i = 0, 4 do
			local a = i / 4 * math.pi
			Kit.Ball(parent, "Hook", 1.6, cf * CFrame.new(-math.cos(a) * 1.4, 8.4 + math.sin(a) * 1.4, 0), if i % 2 == 0 then C(235, 50, 70) else WHITE)
		end
		Kit.Ball(parent, "Gumdrop", 3, cf * CFrame.new(1.4, 0.7, 1), C(170, 110, 255))
		Kit.Ball(parent, "Gumdrop", 2.4, cf * CFrame.new(0.6, 0.5, -1.8), C(80, 200, 255))
	end
end

local function jungle(parent, cf, n)
	if n % 2 == 1 then
		-- Palm
		for i = 0, 3 do
			Kit.Solid(Kit.Cylinder(parent, "Trunk", 2.4, 1.6 - i * 0.15, cf * CFrame.new(i * 0.3 - 0.4, 1.1 + i * 2.1, 0) * CFrame.Angles(0, 0, -0.12), C(170, 115, 65), M.Wood))
		end
		for i = 0, 5 do
			local leaf = cf * CFrame.new(0.6, 8.7, 0) * CFrame.Angles(0, i * math.pi / 3, 0) * CFrame.Angles(0, 0, -0.45) * CFrame.new(1.5, 0, 0)
			Kit.Block(parent, "Leaf", V(3.2, 0.4, 1.5), leaf, if i % 2 == 0 then C(60, 190, 80) else C(90, 215, 90))
		end
		Kit.Ball(parent, "Coconut", 1.1, cf * CFrame.new(0.9, 7.9, 0.7), C(110, 70, 45))
		Kit.Ball(parent, "Coconut", 1.1, cf * CFrame.new(0.2, 7.9, -0.6), C(110, 70, 45))
	else
		Kit.Ball(parent, "Bush", 4, cf * CFrame.new(-1, 1, 0.8), C(60, 175, 75))
		Kit.Ball(parent, "Bush", 3.4, cf * CFrame.new(1.4, 0.9, 1), C(85, 205, 90))
		Kit.Ball(parent, "Bush", 3, cf * CFrame.new(0.5, 0.8, -1.7), C(50, 155, 70))
		Kit.Ball(parent, "Flower", 1, cf * CFrame.new(-1.6, 3, 0.6), C(255, 90, 150))
		Kit.Ball(parent, "Flower", 1, cf * CFrame.new(1.6, 2.7, 0.6), C(255, 220, 70))
		Kit.Ball(parent, "Flower", 0.9, cf * CFrame.new(0.6, 2.3, -2), C(255, 140, 50))
	end
end

local function ice(parent, cf, n)
	if n % 2 == 1 then
		-- Snowman, looking away from the core
		Kit.Solid(Kit.Ball(parent, "Snow", 5, cf * CFrame.new(0, 2, 0), WHITE))
		Kit.Ball(parent, "Snow", 3.6, cf * CFrame.new(0, 5.2, 0), WHITE)
		Kit.Ball(parent, "Snow", 2.6, cf * CFrame.new(0, 7.8, 0), WHITE)
		Kit.Block(parent, "Carrot", V(0.4, 0.4, 1.5), cf * CFrame.new(0, 7.8, -1.8), C(255, 130, 40))
		for _, x in { -0.5, 0.5 } do
			Kit.Ball(parent, "Eye", 0.45, cf * CFrame.new(x, 8.3, -1.1), BLACK)
		end
		Kit.Cylinder(parent, "Scarf", 0.6, 2.8, cf * CFrame.new(0, 6.7, 0), C(235, 60, 70))
		Kit.Cylinder(parent, "HatBrim", 0.3, 3, cf * CFrame.new(0, 8.9, 0), BLACK)
		Kit.Cylinder(parent, "Hat", 1.8, 1.9, cf * CFrame.new(0, 9.9, 0), BLACK)
	else
		for i, spec in { { V(0, 3.5, 0), 9, 0.05 }, { V(1.6, 2, 0.8), 6, -0.3 }, { V(-1.6, 2.2, 0.6), 6, 0.3 }, { V(0.2, 1.4, -1.8), 4.5, 0.1 } } do
			local crystal = Kit.Block(parent, "Crystal", V(1.8, spec[2], 1.8), cf * CFrame.new(spec[1]) * CFrame.Angles(0, i, spec[3]), if i % 2 == 0 then C(120, 215, 255) else C(175, 240, 255), M.Glass)
			crystal.Transparency = 0.15
		end
	end
end

local function disco(parent, cf, n)
	if n % 2 == 1 then
		-- Speaker stack
		Kit.Solid(Kit.Block(parent, "Speaker", V(4.6, 9, 4), cf * CFrame.new(0, 4.5, 0), BLACK))
		for i, spec in { { 2.4, 3.6, C(255, 60, 200) }, { 6, 2.8, C(60, 230, 255) }, { 8.1, 1.2, C(255, 230, 70) } } do
			local face = cf * CFrame.new(0, spec[1], -2) * CFrame.Angles(0, math.pi / 2, 0)
			Kit.Wheel(parent, "Ring", 0.3, spec[2], face, spec[3], M.Neon)
			Kit.Wheel(parent, "Woofer", 0.5, spec[2] * 0.72, face, C(60, 60, 75))
		end
	else
		for i, color in { C(255, 60, 200), C(255, 230, 70), C(60, 230, 255), C(130, 90, 255) } do
			Kit.Solid(Kit.Cylinder(parent, "LightPillar", 1.8, 2.2, cf * CFrame.new(0, i * 1.8 - 0.9, 0), color, M.Neon))
		end
		Kit.Ball(parent, "DiscoBall", 4.6, cf * CFrame.new(0, 9.4, 0), C(225, 230, 245), M.DiamondPlate)
	end
end

local function lava(parent, cf, n)
	if n % 2 == 1 then
		-- Volcano
		for i = 0, 3 do
			Kit.Solid(Kit.Cylinder(parent, "Volcano", 1.6, 6.8 - i * 1.2, cf * CFrame.new(0, 0.8 + i * 1.6, 0), if i % 2 == 0 then C(75, 45, 50) else C(95, 55, 58), M.Basalt))
		end
		Kit.Cylinder(parent, "Lava", 0.5, 2.4, cf * CFrame.new(0, 6.5, 0), C(255, 130, 30), M.Neon)
		Kit.Block(parent, "Flow", V(1, 4.4, 0.5), cf * CFrame.new(0.3, 4.4, -2.2) * CFrame.Angles(-0.6, 0, 0), C(255, 100, 20), M.Neon)
		Kit.Ball(parent, "Blob", 1.2, cf * CFrame.new(0.5, 8, 0.3), C(255, 160, 40), M.Neon)
		Kit.Ball(parent, "Blob", 0.8, cf * CFrame.new(-0.7, 9, -0.3), C(255, 100, 20), M.Neon)
	else
		Kit.Cylinder(parent, "Pool", 0.2, 6.8, cf * CFrame.new(0, 0.1, 0), C(255, 110, 25), M.Neon)
		Kit.Cylinder(parent, "PoolHot", 0.3, 4, cf * CFrame.new(0.4, 0.12, 0.3), C(255, 200, 60), M.Neon)
		for i, spec in { { V(-2, 1.8, 1.6), 5, 0.15 }, { V(2.1, 1.4, 1.2), 4, -0.2 }, { V(0.4, 1.2, -2.3), 3.4, 0.1 } } do
			Kit.Block(parent, "Spike", V(1.5, spec[2], 1.5), cf * CFrame.new(spec[1]) * CFrame.Angles(0, i, spec[3]), C(80, 48, 55), M.Basalt)
		end
	end
end

local function space(parent, cf, n)
	if n % 2 == 1 then
		-- Rocket
		for i = 0, 2 do
			Kit.Block(parent, "Fin", V(0.5, 2.6, 2.2), cf * CFrame.Angles(0, i * math.pi * 2 / 3, 0) * CFrame.new(0, 1.3, 1.9), C(255, 70, 80))
		end
		Kit.Solid(Kit.Cylinder(parent, "Rocket", 6.5, 3, cf * CFrame.new(0, 4.4, 0), WHITE))
		Kit.Cylinder(parent, "Stripe", 0.7, 3.1, cf * CFrame.new(0, 3, 0), C(255, 70, 80))
		Kit.Ball(parent, "Nose", 3, cf * CFrame.new(0, 7.7, 0), C(255, 70, 80))
		Kit.Ball(parent, "Tip", 1.4, cf * CFrame.new(0, 9.2, 0), C(255, 70, 80))
		Kit.Ball(parent, "Porthole", 1.5, cf * CFrame.new(0, 5.6, -1.1), C(90, 210, 255), M.Neon)
		Kit.Cylinder(parent, "Flame", 0.8, 1.8, cf * CFrame.new(0, 0.7, 0), C(255, 170, 40), M.Neon)
	else
		-- Ringed planet
		local colors = if n == 2 then { C(255, 170, 90), C(255, 230, 150) } else { C(120, 130, 255), C(255, 150, 230) }
		Kit.Solid(Kit.Cylinder(parent, "Stand", 2.4, 1.2, cf * CFrame.new(0, 1.2, 0), C(200, 205, 225)))
		Kit.Ball(parent, "Planet", 4.6, cf * CFrame.new(0, 4.8, 0), colors[1])
		Kit.Cylinder(parent, "PlanetRing", 0.3, 6.9, cf * CFrame.new(0, 4.8, 0) * CFrame.Angles(0.35, 0, 0.25), colors[2])
	end
end

-- One per floor. Accent is used for text and glowing bits, Drip is what hangs from the slab.
local THEMES = {
	{ Name = "BUILDING SITE", Slab = C(255, 150, 50), Trim = C(70, 75, 95), Core = C(120, 130, 155), Column = YELLOW, Accent = C(255, 200, 60), Decor = construction },
	{ Name = "CANDY LAND", Slab = C(255, 135, 190), Trim = WHITE, Core = C(255, 190, 220), Column = C(255, 85, 150), Accent = C(255, 150, 205), Decor = candy, Drip = { Color = C(255, 245, 250), Round = true, Width = 2.6 } },
	{ Name = "JUNGLE", Slab = C(95, 200, 80), SlabMaterial = M.Grass, Trim = C(130, 85, 50), Core = C(150, 105, 65), Column = C(110, 75, 45), Accent = C(140, 240, 110), Decor = jungle, Drip = { Color = C(55, 165, 70), Width = 1 } },
	{ Name = "ICE CAVE", Slab = C(160, 230, 255), SlabMaterial = M.Ice, Trim = WHITE, Core = C(130, 200, 240), Column = C(75, 165, 235), Accent = C(150, 235, 255), Decor = ice, Drip = { Color = C(205, 245, 255), Width = 1.5, Pointed = true } },
	{ Name = "DISCO", Slab = C(95, 50, 170), Trim = C(255, 60, 200), TrimMaterial = M.Neon, Core = C(70, 40, 130), Column = C(150, 80, 255), Accent = C(255, 120, 230), Decor = disco },
	{ Name = "VOLCANO", Slab = C(105, 50, 50), SlabMaterial = M.Basalt, Trim = C(255, 105, 25), TrimMaterial = M.Neon, Core = C(90, 45, 50), Column = C(215, 60, 40), Accent = C(255, 150, 60), Decor = lava, Drip = { Color = C(255, 110, 25), Round = true, Width = 2.2, Material = M.Neon } },
	{ Name = "OUTER SPACE", Slab = C(50, 50, 115), Trim = C(150, 110, 255), TrimMaterial = M.Neon, Core = C(65, 65, 140), Column = C(95, 95, 190), Accent = C(190, 170, 255), Decor = space },
}
local LOBBY = { Core = C(95, 110, 150), Column = YELLOW, Accent = C(255, 235, 150) }

-- cframe turned to one of the four sides: -Z points outwards
local function sideFrame(face, y, distance)
	return CFrame.new(0, y, 0) * CFrame.Angles(0, face * math.pi / 2, 0) * CFrame.new(0, 0, -distance)
end

-- Core, columns, windows and bracing between two floors
local function buildStorey(tower, decor, theme, bottom, top, rng)
	local height = top - bottom
	Kit.Solid(Kit.Block(tower, "Core", V(10, height, 10), CFrame.new(0, bottom + height / 2, 0), theme.Core))
	for _, x in { -HALF + 3, HALF - 3 } do
		for _, z in { -HALF + 3, HALF - 3 } do
			Kit.Solid(Kit.Block(tower, "Column", V(3, height, 3), CFrame.new(x, bottom + height / 2, z), theme.Column))
		end
	end
	local y = bottom + 22
	while y + 6 < top - 2 do
		for face = 0, 3 do
			local lit = rng:NextNumber() < 0.4
			Kit.Block(decor, "Window", V(6, 11, 0.4), sideFrame(face, y, 5.1), if lit then theme.Accent else C(205, 235, 255), if lit then M.Neon else M.SmoothPlastic)
		end
		y += 20
	end

	-- Crane bracing. Starts well over head height so it never gets in the way of a throw.
	local low, high = bottom + 15, top - 5
	local cells = math.max(1, math.round((high - low) / 36))
	local cell = (high - low) / cells
	local width = Tower.Size - 9
	local length = math.sqrt(width * width + cell * cell)
	local angle = math.atan2(cell, width)
	for face = 0, 3 do
		for i = 0, cells do
			Kit.Block(decor, "Beam", V(width, 1.6, 1.6), sideFrame(face, low + i * cell, 25), theme.Column)
		end
		for i = 1, cells do
			local middle = low + (i - 0.5) * cell
			Kit.Block(decor, "Brace", V(length, 1.3, 0.8), sideFrame(face, middle, 25.3) * CFrame.Angles(0, 0, angle), theme.Column)
			Kit.Block(decor, "Brace", V(length, 1.3, 0.8), sideFrame(face, middle, 24.7) * CFrame.Angles(0, 0, -angle), theme.Column)
		end
	end
end

local function buildDrips(decor, drip, y, rng)
	for face = 0, 3 do
		for i = 0, 5 do
			local length = rng:NextNumber(2, 7)
			local place = sideFrame(face, y - 2 - length / 2, HALF - drip.Width / 2 - 0.1) * CFrame.new(-24 + i * 9.6, 0, 0)
			if drip.Round then
				Kit.Cylinder(decor, "Drip", length, drip.Width, place, drip.Color, drip.Material)
				Kit.Ball(decor, "Drip", drip.Width, place * CFrame.new(0, -length / 2, 0), drip.Color, drip.Material)
			else
				Kit.Block(decor, "Drip", V(drip.Width, length, drip.Width), place, drip.Color, drip.Material)
				if drip.Pointed then
					Kit.Block(decor, "Drip", V(drip.Width * 0.5, length * 0.6, drip.Width * 0.5), place * CFrame.new(0, -length * 0.7, 0), drip.Color, drip.Material)
				end
			end
		end
	end
end

local function buildFloor(tower, decor, theme, i, y, rng)
	local floor = Kit.Solid(Kit.Block(tower, "Floor" .. i, V(Tower.Size, 2, Tower.Size), CFrame.new(0, y - 1, 0), theme.Slab, theme.SlabMaterial))
	floor:SetAttribute("Floor", i)
	Kit.Block(decor, "Skirt", V(Tower.Size - 1, 1.4, Tower.Size - 1), CFrame.new(0, y - 2.7, 0), theme.Trim, theme.TrimMaterial)
	if theme.Drip then
		buildDrips(decor, theme.Drip, y, rng)
	end

	for face = 0, 3 do
		-- Hazard stripe around the edge, flush with the floor so nothing blocks a drop
		Kit.Block(decor, "Edge", V(Tower.Size, 0.2, 2), sideFrame(face, y + 0.05, HALF - 1), C(255, 220, 40), M.Neon)
		for k = 0, 3 do
			Kit.Block(decor, "EdgeStripe", V(6.5, 0.2, 2), sideFrame(face, y + 0.09, HALF - 1) * CFrame.new(-19.5 + k * 13, 0, 0), BLACK)
		end
		-- Signs on the core
		local sign = Kit.Block(tower, "HeightSign", V(9, 6, 0.4), sideFrame(face, y + 9, 5.2), C(30, 32, 45))
		Kit.Text(sign, Enum.NormalId.Front, string.format("FLOOR %d\n%.1fx LUCK", i, 1 + y * Tower.LuckPerStud), theme.Accent, 40)
		local title = Kit.Block(decor, "ThemeSign", V(9.6, 2.2, 0.6), sideFrame(face, y + 13.3, 5.2), theme.Accent)
		Kit.Text(title, Enum.NormalId.Front, theme.Name, C(30, 32, 45), 40)
		-- Big board between the columns, readable from the plaza
		if i < #Tower.Heights then
			Kit.Block(decor, "BoardFrame", V(32, 12, 0.6), sideFrame(face, y + 24, 26.3), WHITE)
			local board = Kit.Block(decor, "Board", V(30.4, 10.4, 0.6), sideFrame(face, y + 24, 26.7), theme.Slab:Lerp(C(20, 20, 40), 0.55))
			Kit.Text(board, Enum.NormalId.Front, string.format("%.1fx LUCK", 1 + y * Tower.LuckPerStud), theme.Accent:Lerp(WHITE, 0.4), 16)
		end
	end

	local n = 0
	for _, x in { -13, 13 } do
		for _, z in { -13, 13 } do
			n += 1
			-- -Z of the decoration looks out over the nearest corner
			theme.Decor(decor, CFrame.lookAt(V(x, y, z), V(x * 2, y, z * 2)), n)
		end
	end
	if theme.Decor == disco then
		local colors = { C(255, 60, 200), C(60, 230, 255), C(255, 230, 70), C(130, 90, 255) }
		for a = 0, 5 do
			for b = 0, 5 do
				if (a + b) % 2 == 0 then
					Kit.Block(decor, "DanceTile", V(7.6, 0.1, 7.6), CFrame.new(-20 + a * 8, y + 0.01, -20 + b * 8), colors[(a + b * 2) % 4 + 1]:Lerp(C(95, 50, 170), 0.25))
				end
			end
		end
	elseif theme.Decor == space then
		for _ = 1, 24 do
			local size = rng:NextNumber(0.4, 1.1)
			Kit.Block(decor, "Star", V(size, 0.1, size), CFrame.new(rng:NextNumber(-25, 25), y + 0.02, rng:NextNumber(-25, 25)) * CFrame.Angles(0, rng:NextNumber(0, 3), 0), C(255, 250, 200), M.Neon)
		end
	end
end

local function buildLifts(tower, decor)
	for i = 0, #Tower.Heights - 1 do
		local y = if i == 0 then 0.6 else Tower.Heights[i]
		local z = if i == 0 then HALF + 8 else 0
		local x = if i == 0 then 0 else TowerBuilder.LiftX(i)
		local pad = Kit.Solid(Kit.Block(tower, "Lift" .. i, V(9, 0.5, 9), CFrame.new(x, y + 0.25, z), C(60, 235, 255), M.Neon))
		pad.CanQuery = false
		pad.CastShadow = false
		pad:SetAttribute("Floor", i)
		Kit.Block(decor, "LiftFrame", V(10, 0.3, 10), CFrame.new(x, y + 0.15, z), C(40, 50, 80))
		if i > 0 then
			-- Beam of light up to the next floor
			local height = Tower.Heights[i + 1] - 3.4 - (y + 0.5)
			local shaft = Kit.Cylinder(decor, "LiftBeam", height, 7.5, CFrame.new(x, y + 0.5 + height / 2, z), C(90, 235, 255), M.Neon)
			shaft.Transparency = 0.86
		end
		Models.Tag(pad, "FLOOR " .. (i + 1), C(120, 245, 255), 6.5, 6, 90)
		if i > 0 then
			Models.Label(pad, { { Format.Cash(Upgrades.Lift.Cost(i)) .. " UPGRADE" } }, { Height = 7.75, Width = 6, MaxDistance = 30, Plate = true })
		end
		local prompt = Instance.new("ProximityPrompt")
		prompt.Name = "LiftPrompt"
		prompt.ActionText = "Go up"
		prompt.ObjectText = "Floor " .. (i + 1)
		prompt.HoldDuration = 0.4
		prompt.MaxActivationDistance = 9
		prompt.RequiresLineOfSight = false
		prompt.Parent = pad
	end

	-- Gate over the ground lift
	local gate = CFrame.new(0, 0, HALF + 8)
	for _, x in { -7, 7 } do
		for i = 0, 5 do
			Kit.Block(decor, "GatePost", V(2, 2.4, 2), gate * CFrame.new(x, 1.7 + i * 2.4, 0), if i % 2 == 0 then YELLOW else BLACK)
		end
	end
	local beam = Kit.Block(decor, "GateSign", V(18, 5, 2.4), gate * CFrame.new(0, 17.2, 0), C(40, 120, 230))
	Kit.Text(beam, Enum.NormalId.Back, "LIFT", WHITE, 30)
	Kit.Text(beam, Enum.NormalId.Front, "LIFT", WHITE, 30)
	Kit.Triangle(decor, "GateArrow", 9, 5, 2, gate * CFrame.new(0, 22.2, 0), C(90, 255, 140), M.Neon)
end

-- Giant golden safe and a crane dangling an anvil. y = top floor.
local function buildTop(decor, theme, y)
	Kit.Solid(Kit.Block(decor, "Pedestal", V(10, 20, 10), CFrame.new(0, y + 10, 0), theme.Core))
	Kit.Block(decor, "Plate", V(20, 2, 20), CFrame.new(0, y + 21, 0), C(200, 125, 25))

	local safe = CFrame.new(0, y + 35, 0)
	local body = Kit.Solid(Kit.Block(decor, "GoldenSafe", V(26, 26, 26), safe, GOLD))
	Kit.Text(body, Enum.NormalId.Left, "$", C(255, 240, 150), 12)
	Kit.Text(body, Enum.NormalId.Right, "$", C(255, 240, 150), 12)
	for _, a in { -12, 12 } do
		for _, b in { -12, 12 } do
			Kit.Block(decor, "SafeEdge", V(3.4, 27, 3.4), safe * CFrame.new(a, 0, b), C(225, 145, 25))
		end
		Kit.Block(decor, "SafeRim", V(27.2, 3, 27.2), safe * CFrame.new(0, a, 0), C(225, 145, 25))
	end
	for turn = 0, 1 do
		local door = safe * CFrame.Angles(0, turn * math.pi, 0) * CFrame.new(0, 0, -13.4)
		Kit.Block(decor, "Door", V(19, 19, 1.4), door, C(255, 215, 90))
		Kit.Wheel(decor, "Dial", 1.6, 9, door * CFrame.new(1.5, 0, -0.9) * CFrame.Angles(0, math.pi / 2, 0), C(225, 145, 25))
		for i = 0, 2 do
			Kit.Block(decor, "Spoke", V(12, 1.2, 1), door * CFrame.new(1.5, 0, -1.9) * CFrame.Angles(0, 0, i * math.pi / 3), WHITE)
		end
		Kit.Wheel(decor, "Hub", 1.6, 3.4, door * CFrame.new(1.5, 0, -2) * CFrame.Angles(0, math.pi / 2, 0), C(255, 235, 150))
		for _, hinge in { -6, 6 } do
			Kit.Cylinder(decor, "Hinge", 4, 1.6, door * CFrame.new(-9.4, hinge, -0.6), WHITE)
		end
	end

	-- The crane arm runs corner to corner, so it can be 70 long and still stay inside the footprint
	for i = 0, 5 do
		Kit.Block(decor, "Mast", V(3.6, 4, 3.6), CFrame.new(0, y + 50 + i * 4, 0), if i % 2 == 0 then YELLOW else BLACK)
	end
	local arm = CFrame.new(0, y + 73, 0) * CFrame.Angles(0, math.pi / 4, 0)
	Kit.Block(decor, "Arm", V(69, 2, 2.4), arm, YELLOW)
	for i = -3, 3 do
		if i ~= 0 then
			Kit.Block(decor, "ArmBand", V(3.4, 2.2, 2.6), arm * CFrame.new(i * 9.5, 0, 0), BLACK)
		end
	end
	Kit.Block(decor, "Apex", V(2, 10, 2), arm * CFrame.new(0, 6, 0), YELLOW)
	for _, side in { -1, 1 } do
		Kit.Block(decor, "Tie", V(28.8, 0.7, 0.7), arm * CFrame.new(side * 13.5, 6, 0) * CFrame.Angles(0, 0, -side * math.atan2(9, 27)), BLACK)
	end
	Kit.Block(decor, "Cabin", V(5, 5, 5), arm * CFrame.new(4.5, -3.8, 0), C(70, 180, 255))
	Kit.Block(decor, "CabinWindow", V(5.2, 2.2, 4), arm * CFrame.new(4.6, -3.2, 0), C(210, 240, 255))
	Kit.Block(decor, "Counterweight", V(6, 6, 5), arm * CFrame.new(-28, -3.6, 0), C(120, 130, 155))
	Kit.Ball(decor, "Beacon", 2.6, arm * CFrame.new(0, 12, 0), C(255, 60, 60), M.Neon)

	local hook = arm * CFrame.new(26, 0, 0)
	Kit.Block(decor, "Cable", V(0.6, 22, 0.6), hook * CFrame.new(0, -12, 0), BLACK)
	Kit.Block(decor, "AnvilTop", V(9, 2.6, 4), hook * CFrame.new(0, -24.3, 0), C(75, 80, 100))
	Kit.Block(decor, "AnvilWaist", V(3.6, 2.2, 2.8), hook * CFrame.new(0, -26.7, 0), C(60, 65, 82))
	Kit.Block(decor, "AnvilBase", V(6.4, 1.6, 4), hook * CFrame.new(0, -28.6, 0), C(75, 80, 100))
end

function TowerBuilder.Build(map)
	local tower = Kit.Folder("Tower", map)
	local decor = Kit.Folder("Decor", tower)
	local rng = Random.new(11)

	buildStorey(tower, decor, LOBBY, 0, Tower.Heights[1], rng)
	for i, y in Tower.Heights do
		local theme = THEMES[(i - 1) % #THEMES + 1]
		buildFloor(tower, decor, theme, i, y, rng)
		if Tower.Heights[i + 1] then
			buildStorey(tower, decor, theme, y, Tower.Heights[i + 1], rng)
		else
			buildTop(decor, theme, y)
		end
	end

	-- Name of the game above the ground floor
	for face = 0, 3 do
		Kit.Block(decor, "TitleFrame", V(47, 15, 0.6), sideFrame(face, 30, 26.3), YELLOW)
		local title = Kit.Block(decor, "Title", V(45, 13, 0.6), sideFrame(face, 30, 26.7), C(225, 45, 60))
		Kit.Text(title, Enum.NormalId.Front, "DROP A SAFE!", WHITE, 16)
	end
	for n, spot in { V(-14, 0.66, -14), V(14, 0.66, -14), V(-14, 0.66, 14), V(14, 0.66, 14) } do
		construction(decor, CFrame.lookAt(spot, spot * V(2, 1, 2)), n)
	end
	buildLifts(tower, decor)
end

return TowerBuilder
