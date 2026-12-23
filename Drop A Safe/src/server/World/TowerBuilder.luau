--[[
	Map.Tower: the crane-like tower, one theme per floor, a giant golden safe on top.
	Nothing may leave the 56 x 56 footprint, at any height, or it would catch falling safes
	(the only exception is the ground lift). On each floor keep clear: the outer 9 studs, the
	lifts and arrival spots at x = +-20, and everything below 14 studs near the edges.
	Floor decoration sits around (+-13, +-13) and is at most 3.5 studs in radius.
	The looks are Blender pieces named after the theme's Kit, such as CandySlab: see assets/map/STYLE.md.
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
local YELLOW = C(255, 200, 40)
local HALF = Tower.Size / 2

function TowerBuilder.LiftX(floor)
	return if floor % 2 == 0 then Tower.LiftOffset else -Tower.LiftOffset
end

-- One per floor. Kit is the name its Blender pieces start with, Accent is used for text, and the
-- other colours only show when the pieces are not imported.
local THEMES = {
	{ Name = "BUILDING SITE", Kit = "Site", Slab = C(255, 150, 50), Core = C(120, 130, 155), Column = YELLOW, Accent = C(255, 200, 60) },
	{ Name = "CANDY LAND", Kit = "Candy", Slab = C(255, 135, 190), Core = C(255, 190, 220), Column = C(255, 85, 150), Accent = C(255, 150, 205) },
	{ Name = "JUNGLE", Kit = "Jungle", Slab = C(95, 200, 80), Core = C(150, 105, 65), Column = C(110, 75, 45), Accent = C(140, 240, 110) },
	{ Name = "ICE CAVE", Kit = "Ice", Slab = C(160, 230, 255), Core = C(130, 200, 240), Column = C(75, 165, 235), Accent = C(150, 235, 255) },
	{ Name = "DISCO", Kit = "Disco", Slab = C(95, 50, 170), Core = C(70, 40, 130), Column = C(150, 80, 255), Accent = C(255, 120, 230) },
	{ Name = "VOLCANO", Kit = "Volcano", Slab = C(105, 50, 50), Core = C(90, 45, 50), Column = C(215, 60, 40), Accent = C(255, 150, 60) },
	{ Name = "OUTER SPACE", Kit = "Space", Slab = C(50, 50, 115), Core = C(65, 65, 140), Column = C(95, 95, 190), Accent = C(190, 170, 255) },
}
local LOBBY = { Kit = "Site", CorePiece = "LobbyCore", Core = C(95, 110, 150), Column = YELLOW }

-- cframe turned to one of the four sides: -Z points outwards
local function sideFrame(face, y, distance)
	return CFrame.new(0, y, 0) * CFrame.Angles(0, face * math.pi / 2, 0) * CFrame.new(0, 0, -distance)
end

-- Stacks copies of a piece from y up to top, stretched a little so they fit exactly.
-- places: where to put each copy, relative to its height
local function stack(decor, piece, height, y, top, places)
	local count = math.max(1, math.round((top - y) / height))
	local each = (top - y) / count
	for i = 0, count - 1 do
		for _, place in places do
			Kit.Piece(decor, piece, CFrame.new(0, y + i * each, 0) * place, { Scale = V(1, each / height, 1) })
		end
	end
end

-- Core, columns and bracing between two floors
local function buildStorey(tower, decor, theme, bottom, top)
	local height = top - bottom
	local core = theme.CorePiece or theme.Kit .. "Core"
	Kit.Hull(Kit.Block(tower, "Core", V(10, height, 10), CFrame.new(0, bottom + height / 2, 0), theme.Core), core)
	stack(decor, core, 20, bottom, top - 1, { CFrame.new() })

	local corners, sides = {}, {}
	for face = 0, 3 do
		local turn = CFrame.Angles(0, face * math.pi / 2, 0)
		local corner = turn * CFrame.new(HALF - 3, 0, HALF - 3)
		Kit.Hull(Kit.Block(tower, "Column", V(3, height, 3), CFrame.new(0, bottom + height / 2, 0) * corner, theme.Column), theme.Kit .. "Column")
		table.insert(corners, corner)
		table.insert(sides, turn * CFrame.new(0, 0, -25))
	end
	stack(decor, theme.Kit .. "Column", 15, bottom, top - 1, corners)
	-- The bracing starts well over head height so it never gets in the way of a throw
	stack(decor, theme.Kit .. "Truss", 30, bottom + 15, top - 3, sides)
end

-- Thin plate with text on its front. surface: how far its face is from the middle of the tower
local function plate(parent, name, size, face, y, surface, color, text, textColor, pixels)
	local p = Kit.Block(parent, name, V(size.X, size.Y, 0.2), sideFrame(face, y, surface - 0.1), color)
	Kit.Text(p, Enum.NormalId.Front, text, textColor, pixels)
end

local function buildFloor(tower, decor, theme, i, y)
	local floor = Kit.Hull(Kit.Block(tower, "Floor" .. i, V(Tower.Size, 2, Tower.Size), CFrame.new(0, y - 1, 0), theme.Slab), theme.Kit .. "Slab")
	floor:SetAttribute("Floor", i)

	for face = 0, 3 do
		Kit.Piece(decor, theme.Kit .. "Slab", CFrame.new(0, y, 0) * CFrame.Angles(0, face * math.pi / 2, 0))
		-- Signs on the core
		Kit.Piece(decor, "CoreSign", sideFrame(face, y + 9, 5.2))
		plate(tower, "HeightSign", V(9, 6), face, y + 9, 5.5, C(30, 32, 45), string.format("FLOOR %d\n%.1fx LUCK", i, 1 + y * Tower.LuckPerStud), theme.Accent, 40)
		plate(decor, "ThemeSign", V(9.6, 2.2), face, y + 13.3, 5.5, theme.Accent, theme.Name, C(30, 32, 45), 40)
		-- Big board between the columns, readable from the plaza
		if i < #Tower.Heights then
			Kit.Piece(decor, "LuckBoard", sideFrame(face, y + 24, 26.3))
			plate(decor, "Board", V(30.4, 10.4), face, y + 24, 26.7, theme.Slab:Lerp(C(20, 20, 40), 0.55), string.format("%.1fx LUCK", 1 + y * Tower.LuckPerStud), theme.Accent:Lerp(WHITE, 0.4), 16)
		end
	end

	for _, x in { -13, 13 } do
		for _, z in { -13, 13 } do
			-- The front of the decoration looks out over the nearest corner
			Kit.Piece(decor, theme.Kit .. (if x == z then "DecorA" else "DecorB"), CFrame.lookAt(V(x, y, z), V(x * 2, y, z * 2)))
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
		Kit.Piece(decor, "LiftPad", CFrame.new(x, y, z))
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
	local gate = CFrame.new(0, 0.6, HALF + 8)
	Kit.Piece(decor, "LiftGate", gate)
	for _, side in { -1, 1 } do
		local sign = Kit.Block(decor, "GateSign", V(16, 4, 0.2), gate * CFrame.new(0, 17.2, side * 1.2), C(40, 120, 230))
		Kit.Text(sign, if side < 0 then Enum.NormalId.Front else Enum.NormalId.Back, "LIFT", WHITE, 30)
	end
end

function TowerBuilder.Build(map)
	local tower = Kit.Folder("Tower", map)
	local decor = Kit.Folder("Decor", tower)

	buildStorey(tower, decor, LOBBY, 0.6, Tower.Heights[1])
	for i, y in Tower.Heights do
		local theme = THEMES[(i - 1) % #THEMES + 1]
		buildFloor(tower, decor, theme, i, y)
		if Tower.Heights[i + 1] then
			buildStorey(tower, decor, theme, y, Tower.Heights[i + 1])
		else
			-- Giant golden safe with a crane on it. The arm runs corner to corner, so it can be 70 long
			-- and still stay inside the footprint.
			Kit.Piece(decor, "TopSafe", CFrame.new(0, y, 0), { Name = "GoldenSafe" })
			Kit.Piece(decor, "TopCrane", CFrame.new(0, y + 48, 0) * CFrame.Angles(0, math.pi / 4, 0))
		end
	end

	-- Name of the game above the ground floor
	for face = 0, 3 do
		Kit.Piece(decor, "TitleSign", sideFrame(face, 30, 26.3))
		plate(decor, "Title", V(45, 13), face, 30, 26.7, C(225, 45, 60), "DROP A SAFE!", WHITE, 16)
	end
	for n, spot in { V(-14, 0.66, -14), V(14, 0.66, -14), V(-14, 0.66, 14), V(14, 0.66, 14) } do
		Kit.Piece(decor, if n % 2 == 1 then "SiteDecorA" else "SiteDecorB", CFrame.lookAt(spot, spot * V(2, 1, 2)))
	end
	buildLifts(tower, decor)
end

return TowerBuilder
