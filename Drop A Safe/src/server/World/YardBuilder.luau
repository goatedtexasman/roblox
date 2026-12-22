-- Map.Yard: the safe stands in Config.Safes order, under a big sign so new players start here.
-- The gaps between stands lead to the lift: keep them open. Safes land here too, so only the
-- stands and side fences are solid.
local Shared = game:GetService("ReplicatedStorage").Shared
local World = require(Shared.Config.World)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local YardBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local BLACK = C(35, 35, 45)
local YELLOW = C(255, 200, 40)

local function buildStand(yard, decor, tier, x)
	local z = World.YardZ
	local stand = Kit.Solid(Kit.Block(yard, tier.Id, V(9, 1.5, 9), CFrame.new(x, 1.3, z), C(50, 55, 75)))
	Kit.Block(decor, "StandGlow", V(9.6, 0.4, 9.6), CFrame.new(x, 1.5, z), tier.Color:Lerp(WHITE, 0.2), M.Neon)
	local model = Models.Safe(tier)
	model:PivotTo(CFrame.new(x, 4.9, z) * CFrame.Angles(0, math.pi, 0))
	model.PrimaryPart.Anchored = true
	model.Parent = stand
	-- The price from across the map, the rest once you walk up
	Models.Tag(stand, if tier.Cost == 0 then "FREE" else Format.Cash(tier.Cost), tier.Color:Lerp(WHITE, 0.35), 7.6, 6.5, 260)
	Models.Label(stand, {
		{ tier.Name, tier.Color:Lerp(WHITE, 0.35) },
		{ tier.Luck .. "x LUCK" },
	}, { Height = 9.4, Width = 6.5, MaxDistance = 35, Plate = true })
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "SafePrompt"
	prompt.ActionText = if tier.Cost == 0 then "Grab (free)" else "Buy " .. Format.Cash(tier.Cost)
	prompt.ObjectText = tier.Name
	prompt.MaxActivationDistance = 9
	prompt.RequiresLineOfSight = false
	prompt.Parent = stand
	-- Awning post right behind the stand, clear of the gaps
	Kit.Cylinder(decor, "Post", 14, 1, CFrame.new(x, 7.6, z - 5.2), WHITE)

	if tier.Cost == 0 then
		-- Big arrow over the one everybody can take
		local shaft = Kit.Block(decor, "StartArrow", V(6, 5, 1.6), CFrame.new(x, 23, z + 2), C(90, 235, 110))
		Kit.Text(shaft, Enum.NormalId.Back, "FREE", WHITE, 30)
		Kit.Text(shaft, Enum.NormalId.Front, "FREE", WHITE, 30)
		Kit.Triangle(decor, "StartArrow", 11, 5.5, 1.6, CFrame.new(x, 17.75, z + 2), C(90, 235, 110), nil, true)
	end
end

-- Painted arrow on the ground pointing to -Z
local function chevron(decor, z, color)
	for _, side in { -1, 1 } do
		Kit.Block(decor, "Chevron", V(5, 0.2, 1.6), CFrame.new(side * 1.6, 0.72, z + 1.6) * CFrame.Angles(0, -side * math.pi / 4, 0), color, M.Neon)
	end
end

function YardBuilder.Build(map)
	local yard = Kit.Folder("Yard", map)
	local decor = Kit.Folder("Decor", yard)
	local z = World.YardZ
	local width = #Safes * 13 + 6

	Kit.Block(decor, "Floor", V(width, 0.2, 22), CFrame.new(0, 0.6, z + 1), C(75, 85, 115))
	for _, side in { -1, 1 } do
		Kit.Block(decor, "FloorLine", V(width, 0.2, 1), CFrame.new(0, 0.64, z + 1 + side * 10.5), YELLOW)
		Kit.Block(decor, "FloorLine", V(1, 0.2, 20), CFrame.new(side * (width / 2 - 0.5), 0.64, z + 1), YELLOW)
	end

	for i, tier in Safes do
		buildStand(yard, decor, tier, (i - (#Safes + 1) / 2) * 13)
	end

	-- Striped awning behind the price tags
	local panels = 14
	local panel = width / panels
	for i = 0, panels - 1 do
		local x = -width / 2 + (i + 0.5) * panel
		local color = if i % 2 == 0 then C(240, 65, 75) else WHITE
		Kit.Block(decor, "Awning", V(panel, 0.7, 8), CFrame.new(x, 15.4, z - 5) * CFrame.Angles(math.rad(14), 0, 0), color)
		Kit.Block(decor, "Valance", V(panel, 1.6, 0.5), CFrame.new(x, 13.8, z - 1.1), color)
	end

	local board = CFrame.new(0, 21.5, z - 5)
	Kit.Block(decor, "SignFrame", V(46, 9.6, 0.8), board, YELLOW)
	local sign = Kit.Block(decor, "YardSign", V(44, 7.6, 1.6), board, C(40, 45, 75))
	Kit.Text(sign, Enum.NormalId.Back, "GRAB A SAFE!", C(255, 225, 80), 20)
	Kit.Text(sign, Enum.NormalId.Front, "SAFE YARD", C(255, 225, 80), 20)
	for i = 0, 10 do
		for _, side in { -1, 1 } do
			Kit.Ball(decor, "Bulb", 1.1, board * CFrame.new(-22.5 + i * 4.5, side * 4.3, 0), if i % 2 == 0 then C(255, 245, 190) else C(255, 120, 120), M.Neon)
		end
	end

	-- Side fences
	for _, side in { -1, 1 } do
		local x = side * (width / 2 + 1)
		for i = 0, 3 do
			Kit.Solid(Kit.Block(decor, "FencePost", V(1.2, 5, 1.2), CFrame.new(x, 3, z - 9 + i * 6.4), if i % 2 == 0 then YELLOW else BLACK))
		end
		for _, y in { 2.2, 4.3 } do
			Kit.Solid(Kit.Block(decor, "FenceRail", V(0.6, 1, 19), CFrame.new(x, y, z + 0.6), YELLOW))
		end
	end

	-- How to play, facing the way players arrive from
	local help = CFrame.new(width / 2 - 1, 9.5, z + 16) * CFrame.Angles(0, math.rad(-20), 0)
	for _, x in { -6, 6 } do
		Kit.Block(decor, "HelpPost", V(1, 9, 1), help * CFrame.new(x, -5, 0), WHITE)
	end
	Kit.Block(decor, "HelpFrame", V(17.6, 12.6, 0.6), help, YELLOW)
	local helpBoard = Kit.Block(decor, "HelpBoard", V(16.4, 11.4, 1), help, C(40, 45, 75))
	Kit.Text(helpBoard, Enum.NormalId.Back, "1. Grab a safe\n2. Ride the lift\n3. DROP IT!\n4. Take the loot home", WHITE, 30)

	for _, at in { 88, 82, 76 } do
		chevron(decor, at, C(90, 235, 110))
	end
	for _, at in { 48, 43.5 } do
		chevron(decor, at, C(60, 200, 255))
	end
end

return YardBuilder
