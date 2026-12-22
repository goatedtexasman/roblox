-- Map.Plots: one base per player and Grandpa's Garage (the last plot).
-- Decoration goes in Plot<n>.Decor so it never mixes with the parts PlotService looks up.
local Shared = game:GetService("ReplicatedStorage").Shared
local World = require(Shared.Config.World)
local Models = require(Shared.Util.Models)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local PlotBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local COLORS = { C(255, 85, 85), C(255, 155, 45), C(255, 215, 50), C(80, 215, 110), C(65, 175, 255), C(170, 105, 255) }
local OLD_WOOD = C(150, 105, 70)

-- frame: centre of the pad. The pad's top is at +0.5, the grass at -0.5.

local function decorateBase(decor, frame, color)
	local halfX, halfZ = World.PlotSize.X / 2, World.PlotSize.Z / 2
	local dark = color:Lerp(C(30, 20, 60), 0.3)
	-- Open roof frame on chunky posts
	for _, x in { -halfX, halfX } do
		for _, z in { -halfZ, 0, halfZ } do
			Kit.Solid(Kit.Block(decor, "Post", V(2.6, 18, 2.6), frame * CFrame.new(x, 9, z), WHITE))
			Kit.Ball(decor, "Finial", 3, frame * CFrame.new(x, 19.8, z), C(255, 215, 80))
		end
		Kit.Block(decor, "RoofBeam", V(2, 2, World.PlotSize.Z), frame * CFrame.new(x, 17.4, 0), color)
		Kit.Block(decor, "WallCap", V(2.4, 0.8, World.PlotSize.Z), frame * CFrame.new(x, 9.2, 0), WHITE)
		for i = 0, 1 do
			Kit.Block(decor, "WallPanel", V(1.8, 6, 16), frame * CFrame.new(x, 4.8, -11.5 + i * 23), dark)
		end
	end
	for _, z in { -halfZ, 0, halfZ } do
		Kit.Block(decor, "RoofBeam", V(World.PlotSize.X, 2, 2), frame * CFrame.new(0, 17.5, z), color)
	end
	Kit.Block(decor, "WallCap", V(World.PlotSize.X, 0.8, 2.4), frame * CFrame.new(0, 9.2, halfZ), WHITE)
	Kit.Block(decor, "SignFrame", V(27.6, 6.4, 0.6), frame * CFrame.new(0, 12, halfZ), C(255, 215, 80))

	-- Bunting and banners at the front
	local flags = { color, WHITE, C(255, 215, 80) }
	for i = 0, 6 do
		Kit.Triangle(decor, "Bunting", 6, 4, 0.3, frame * CFrame.new(-22.5 + i * 7.5, 14.5, -halfZ), flags[i % 3 + 1], M.Fabric, true)
	end
	for _, x in { -halfX, halfX } do
		local banner = Kit.Block(decor, "Banner", V(5, 9, 0.4), frame * CFrame.new(x, 10.5, -halfZ - 1.6), color)
		Kit.Text(banner, Enum.NormalId.Front, "$", WHITE, 20)
		-- Flower box beside the entrance
		local box = frame * CFrame.new(math.sign(x) * 24, 0, -halfZ - 2.4)
		Kit.Solid(Kit.Block(decor, "FlowerBox", V(8, 2, 2.6), box * CFrame.new(0, 0.5, 0), C(170, 115, 70), M.WoodPlanks))
		for i = -1, 1 do
			Kit.Ball(decor, "Flower", 2.4, box * CFrame.new(i * 2.5, 2, 0), if i == 0 then C(255, 225, 90) else C(255, 110, 160))
		end
	end

	-- Floor
	local light = color:Lerp(WHITE, 0.6)
	Kit.Block(decor, "Carpet", V(12, 0.2, World.PlotSize.Z - 2), frame * CFrame.new(0, 0.45, 0), light)
	for _, x in { -halfX + 3, halfX - 3 } do
		Kit.Block(decor, "FloorLine", V(1.4, 0.2, World.PlotSize.Z - 4), frame * CFrame.new(x, 0.45, 0), light)
	end
end

local function decorateGarage(decor, frame)
	local halfX, halfZ = World.PlotSize.X / 2, World.PlotSize.Z / 2
	local plank = C(170, 122, 82)
	local rust = C(175, 90, 55)
	-- Upper walls. The back one sits behind the name sign.
	for _, x in { -halfX, halfX } do
		Kit.Solid(Kit.Block(decor, "UpperWall", V(1.5, 8, 46), frame * CFrame.new(x, 13, 0), plank, M.WoodPlanks))
		Kit.Solid(Kit.Block(decor, "FrontPost", V(4, 17, 2), frame * CFrame.new(x - math.sign(x), 8.5, -halfZ - 0.4), OLD_WOOD, M.Wood))
	end
	Kit.Solid(Kit.Block(decor, "UpperWall", V(62, 8, 1), frame * CFrame.new(0, 13, halfZ + 1.4), plank, M.WoodPlanks))

	-- Gable roof with patches
	local rise, run = 12, 33
	local slope = math.atan2(rise, run)
	for _, side in { -1, 1 } do
		local sheet = frame * CFrame.new(side * run / 2, 17.9 + rise / 2, 0.5) * CFrame.Angles(0, 0, -side * slope)
		Kit.Solid(Kit.Block(decor, "Roof", V(37, 1.2, 54), sheet, C(150, 65, 55), M.CorrodedMetal))
		Kit.Block(decor, "RoofPatch", V(9, 0.4, 11), sheet * CFrame.new(side * 6, 0.7, -12) * CFrame.Angles(0, 0.15, 0), C(110, 150, 160), M.CorrodedMetal)
		Kit.Block(decor, "RoofPatch", V(8, 0.4, 8), sheet * CFrame.new(-side * 5, 0.7, 11) * CFrame.Angles(0, -0.2, 0), C(200, 150, 80), M.WoodPlanks)
	end
	Kit.Block(decor, "Ridge", V(3, 1.4, 55), frame * CFrame.new(0, 30.2, 0.5), C(105, 45, 40))
	Kit.Triangle(decor, "Gable", 64, 11.6, 1, frame * CFrame.new(0, 22.8, -halfZ - 0.4), plank, M.WoodPlanks)
	Kit.Triangle(decor, "Gable", 64, 11.6, 1, frame * CFrame.new(0, 22.8, halfZ + 1.4), plank, M.WoodPlanks)
	Kit.Block(decor, "Chimney", V(4, 11, 4), frame * CFrame.new(19, 27, 10), C(165, 85, 70), M.Brick)
	Kit.Block(decor, "ChimneyCap", V(5, 1, 5), frame * CFrame.new(19, 32.8, 10), C(90, 85, 90))

	-- Rolled-up garage door
	Kit.Block(decor, "Lintel", V(62, 1.6, 2.2), frame * CFrame.new(0, 17, -halfZ - 0.4), OLD_WOOD, M.Wood)
	Kit.Wheel(decor, "DoorRoll", 54, 3, frame * CFrame.new(0, 15.2, -halfZ + 1.6), C(150, 155, 165), M.Metal)
	Kit.Block(decor, "DoorSlat", V(54, 1.6, 0.4), frame * CFrame.new(0, 13.4, -halfZ + 0.2) * CFrame.Angles(0, 0, math.rad(1.2)), C(185, 190, 200), M.DiamondPlate)

	local sign = Kit.Block(decor, "GarageSign", V(28, 5, 0.6), frame * CFrame.new(0, 21, -halfZ - 1.5) * CFrame.Angles(0, 0, math.rad(-2.5)), C(60, 45, 40), M.Wood)
	Kit.Text(sign, Enum.NormalId.Front, "GRANDPA'S GARAGE", C(255, 215, 110), 25)

	for _, x in { -18, 0, 18 } do
		Kit.Block(decor, "Cord", V(0.2, 5, 0.2), frame * CFrame.new(x, 18.5, 6), C(40, 35, 35))
		local bulb = Kit.Ball(decor, "Bulb", 1.4, frame * CFrame.new(x, 15.6, 6), C(255, 230, 150), M.Neon)
		local light = Instance.new("PointLight")
		light.Range = 28
		light.Brightness = 1.4
		light.Color = C(255, 220, 160)
		light.Parent = bulb
	end

	-- Oil stains
	for _, spot in { V(-17, 0.47, -14), V(9, 0.47, -8), V(-8, 0.47, 6) } do
		Kit.Cylinder(decor, "OilStain", 0.12, 5, frame * CFrame.new(spot), C(70, 66, 70))
	end

	-- Junk outside
	for i = 0, 2 do
		Kit.Solid(Kit.Cylinder(decor, "Tyre", 1.3, 4.4, frame * CFrame.new(36, 0.15 + i * 1.3, -17), C(40, 40, 46)))
	end
	Kit.Cylinder(decor, "TyreHole", 0.2, 2.2, frame * CFrame.new(36, 3.45, -17), C(95, 95, 105))
	for i, spot in { V(-35.5, 1.7, -18), V(-35.5, 1.7, -13.5), V(-39, 1.7, -16) } do
		Kit.Solid(Kit.Cylinder(decor, "OilDrum", 4.4, 3.2, frame * CFrame.new(spot), if i == 2 then C(70, 130, 160) else rust, M.CorrodedMetal))
	end
	-- Rusty car on bricks
	local car = frame * CFrame.new(40, -0.5, 3) * CFrame.Angles(0, 0.2, 0)
	Kit.Solid(Kit.Block(decor, "OldCar", V(6, 2.4, 13), car * CFrame.new(0, 3, 0), rust, M.CorrodedMetal))
	Kit.Solid(Kit.Block(decor, "OldCarCabin", V(5.4, 2.4, 6), car * CFrame.new(0, 5.4, 0.8), C(120, 170, 175)))
	Kit.Block(decor, "OldCarRoof", V(5.8, 0.5, 6.4), car * CFrame.new(0, 6.8, 0.8), rust, M.CorrodedMetal)
	for _, x in { -2.2, 2.2 } do
		for _, z in { -4, 4 } do
			Kit.Block(decor, "Bricks", V(1.6, 1.8, 2.4), car * CFrame.new(x, 0.9, z), C(180, 85, 70), M.Brick)
		end
	end
	local warning = frame * CFrame.new(-19, 0, -halfZ - 5) * CFrame.Angles(0, 0, math.rad(4))
	Kit.Block(decor, "WarningPost", V(0.8, 6, 0.8), warning * CFrame.new(0, 2.5, 0), OLD_WOOD, M.Wood)
	local warningSign = Kit.Block(decor, "WarningSign", V(9, 4.4, 0.5), warning * CFrame.new(0, 6.4, -0.3), C(245, 235, 210), M.Wood)
	Kit.Text(warningSign, Enum.NormalId.Front, "KEEP OUT\n(nap time)", C(210, 50, 50), 30)
end

local function buildPlot(plots, i)
	local isGarage = i == World.PlotCount
	local color = if isGarage then OLD_WOOD else COLORS[(i - 1) % #COLORS + 1]
	local frame = Kit.PlotFrame(i)
	local size = World.PlotSize
	local plot = Instance.new("Model")
	plot.Name = "Plot" .. i
	plot:SetAttribute("Index", i)
	plot.Parent = plots

	local pad = Kit.Solid(Kit.Block(plot, "Pad", size, frame, if isGarage then C(165, 160, 160) else color:Lerp(WHITE, 0.3), if isGarage then M.Concrete else nil))
	plot.PrimaryPart = pad
	local wallMaterial = if isGarage then M.WoodPlanks else nil
	for _, side in { -1, 1 } do
		Kit.Solid(Kit.Block(plot, "Wall", V(1.5, 9, size.Z), frame * CFrame.new(side * size.X / 2, 4.5, 0), color, wallMaterial))
	end
	Kit.Solid(Kit.Block(plot, "Wall", V(size.X, 9, 1.5), frame * CFrame.new(0, 4.5, size.Z / 2), color, wallMaterial))

	for slot = 1, 10 do
		local column = (slot - 1) % 5
		local row = math.floor((slot - 1) / 5)
		local pedestal = Kit.Solid(Kit.Block(plot, "Slot" .. slot, V(5, 2.5, 5), frame * CFrame.new((column - 2) * 11, 1.7, 14 - row * 15), C(245, 245, 250)))
		pedestal:SetAttribute("Slot", slot)
	end

	local spawn = Kit.Solid(Kit.Block(plot, "Spawn", V(8, 0.4, 8), frame * CFrame.new(0, 0.6, -13), color, M.Neon))
	spawn.CanCollide = false
	spawn.CastShadow = false
	local lock = Kit.Solid(Kit.Block(plot, "LockPad", V(7, 0.5, 7), frame * CFrame.new(22, 0.7, -17), C(255, 70, 70), M.Neon))
	Kit.Text(lock, Enum.NormalId.Top, "LOCK", WHITE, 30).Rotation = -90 -- reads right as you walk in
	-- PromptController writes the seconds here while the lock is on or recharging
	Models.Label(lock, { { "" } }, { Height = 7, Width = 5, MaxDistance = 60 })

	local dome = Kit.Block(plot, "Shield", V(size.X + 2, 16, size.Z + 2), frame * CFrame.new(0, 8, 0), C(80, 190, 255), M.ForceField)
	dome.Transparency = 1

	local sign = Kit.Solid(Kit.Block(plot, "Sign", V(26, 5, 1), frame * CFrame.new(0, 12, size.Z / 2), C(30, 32, 45)))
	Kit.Text(sign, Enum.NormalId.Front, "Empty base", if isGarage then C(255, 215, 110) else color, 30)

	local decor = Kit.Folder("Decor", plot)
	if isGarage then
		decorateGarage(decor, frame)
	else
		decorateBase(decor, frame, color)
	end
end

function PlotBuilder.Build(map)
	local plots = Kit.Folder("Plots", map)
	for i = 1, World.PlotCount do
		buildPlot(plots, i)
	end
end

return PlotBuilder
