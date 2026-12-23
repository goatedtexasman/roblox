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

local function buildStand(yard, decor, tier, x)
	local z = World.YardZ
	local stand = Kit.Hull(Kit.Block(yard, tier.Id, V(9, 1.5, 9), CFrame.new(x, 1.3, z), C(50, 55, 75)), "YardStand")
	Kit.Piece(decor, "YardStand", CFrame.new(x, 0.55, z))
	Kit.Block(decor, "StandGlow", V(9.6, 0.4, 9.6), CFrame.new(x, 1.55, z), tier.Color:Lerp(WHITE, 0.2), M.Neon)
	local model = Models.Safe(tier)
	model:PivotTo(CFrame.new(x, 4.9, z) * CFrame.Angles(0, math.pi, 0))
	model.PrimaryPart.Anchored = true
	model.Parent = stand
	-- The price from across the map, the rest once you walk up
	Models.Tag(stand, if tier.Cost == 0 then "FREE" else Format.Cash(tier.Cost), tier.Color:Lerp(WHITE, 0.35), 9.1, 6.5, 260)
	Models.Label(stand, {
		{ tier.Name, tier.Color:Lerp(WHITE, 0.35) },
		{ tier.Luck .. "x LUCK" },
	}, { Height = 10.9, Width = 6.5, MaxDistance = 35, Plate = true })
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "SafePrompt"
	prompt.ActionText = if tier.Cost == 0 then "Grab (free)" else "Buy " .. Format.Cash(tier.Cost)
	prompt.ObjectText = tier.Name
	prompt.MaxActivationDistance = 9
	prompt.RequiresLineOfSight = false
	prompt.Parent = stand

	if tier.Cost == 0 then
		-- Big arrow over the one everybody can take
		local tip = CFrame.new(x, 15, z + 2)
		Kit.Piece(decor, "StartArrow", tip)
		local word = Kit.Block(decor, "StartArrowText", V(6, 5, 1.86), tip * CFrame.new(0, 8, 0), C(90, 235, 110))
		word.Transparency = 1
		Kit.Text(word, Enum.NormalId.Back, "FREE", WHITE, 30)
		Kit.Text(word, Enum.NormalId.Front, "FREE", WHITE, 30)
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

	-- Turned round because the stands are a little off the middle
	Kit.Piece(decor, "YardFloor", CFrame.new(0, 0.6, z + 1) * CFrame.Angles(0, math.pi, 0), { NoShadow = true })
	Kit.Piece(decor, "YardAwning", CFrame.new(0, 0.6, z - 5))
	for _, side in { -1, 1 } do
		local sign = Kit.Block(decor, "YardSign", V(44, 7.6, 0.2), CFrame.new(0, 22.1, z - 5 + side * 0.7), C(40, 45, 75))
		local face = if side > 0 then Enum.NormalId.Back else Enum.NormalId.Front
		Kit.Text(sign, face, if side > 0 then "GRAB A SAFE!" else "SAFE YARD", C(255, 225, 80), 20)
		Kit.Piece(decor, "YardFence", CFrame.new(side * (width / 2 + 1), 0.6, z + 0.6))
	end

	for i, tier in Safes do
		buildStand(yard, decor, tier, (i - (#Safes + 1) / 2) * 13)
	end

	-- How to play, facing the way players arrive from
	local help = CFrame.new(width / 2 - 1, 0.6, z + 16) * CFrame.Angles(0, math.rad(-20), 0)
	Kit.Piece(decor, "HelpSign", help)
	local helpBoard = Kit.Block(decor, "HelpBoard", V(16.4, 11.4, 0.2), help * CFrame.new(0, 9.5, 0.4), C(40, 45, 75))
	Kit.Text(helpBoard, Enum.NormalId.Back, "1. Grab a safe\n2. Ride the lift\n3. DROP IT!\n4. Take the loot home", WHITE, 30)

	for _, at in { 88, 82, 76 } do
		chevron(decor, at, C(90, 235, 110))
	end
	for _, at in { 48, 43.5 } do
		chevron(decor, at, C(60, 200, 255))
	end
end

return YardBuilder
