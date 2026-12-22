--[[
	Builds the whole greybox map in code: plaza, tower, safe yard, bases and smashable props.
	Returns the Map folder. Services find things by name and attribute, so pieces can be
	restyled by hand in Studio as long as those stay:
	  Map.Tower.Floor<n>, Map.Tower.Lift<n> (n = floor it starts from, 0 = ground)
	  Map.Yard.<SafeId>                      Map.Plots.Plot<n> (Pad, Slot1..10, Spawn, LockPad, Sign)
	  Map.Props.<model>                      Map.Ground (parts loot can land on)
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage.Shared
local Tower = require(Shared.Config.Tower)
local World = require(Shared.Config.World)
local Safes = require(Shared.Config.Safes)
local Upgrades = require(Shared.Config.Upgrades)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)

local MapBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material

local PLOT_COLORS = { C(255, 90, 90), C(255, 165, 50), C(250, 220, 60), C(90, 215, 110), C(70, 180, 255), C(170, 110, 255), C(170, 160, 150) }

local function folder(name, parent)
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function block(parent, name, size, cframe, color, material)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cframe
	p.Color = color
	p.Material = material or M.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- Flat disc lying on the ground, top surface at y
local function disc(parent, name, radius, y, thickness, color, material)
	local p = block(parent, name, Vector3.new(thickness, radius * 2, radius * 2), CFrame.new(0, y - thickness / 2, 0) * CFrame.Angles(0, 0, math.rad(90)), color, material)
	p.Shape = Enum.PartType.Cylinder
	return p
end

local function buildGround(map)
	local ground = folder("Ground", map)
	block(ground, "Grass", Vector3.new(700, 20, 700), CFrame.new(0, -10, 0), C(105, 190, 85), M.Grass)
	disc(ground, "Plaza", World.PlazaRadius, 0.4, 1, C(165, 170, 180), M.Concrete)
	disc(ground, "Bullseye1", 90, 0.5, 1, C(235, 80, 80), M.Concrete)
	disc(ground, "Bullseye2", 66, 0.6, 1, C(240, 240, 240), M.Concrete)
end

function MapBuilder.LiftX(floor)
	return if floor % 2 == 0 then Tower.LiftOffset else -Tower.LiftOffset
end

local function buildTower(map)
	local tower = folder("Tower", map)
	local top = Tower.Heights[#Tower.Heights]
	local half = Tower.Size / 2
	for _, x in { -half + 3, half - 3 } do
		for _, z in { -half + 3, half - 3 } do
			block(tower, "Column", Vector3.new(3, top, 3), CFrame.new(x, top / 2, z), C(70, 75, 90), M.Metal)
		end
	end
	block(tower, "Core", Vector3.new(10, top, 10), CFrame.new(0, top / 2, 0), C(90, 95, 115), M.Metal)

	for i, y in Tower.Heights do
		local hue = Color3.fromHSV((i - 1) / #Tower.Heights, 0.55, 1)
		local floor = block(tower, "Floor" .. i, Vector3.new(Tower.Size, 2, Tower.Size), CFrame.new(0, y - 1, 0), hue, M.SmoothPlastic)
		floor:SetAttribute("Floor", i)
		-- Hazard stripe around the edge, flush with the floor so nothing blocks a drop
		for _, side in { -1, 1 } do
			for _, spec in { { Vector3.new(Tower.Size, 0.2, 2), Vector3.new(0, 0, side * (half - 1)) }, { Vector3.new(2, 0.2, Tower.Size), Vector3.new(side * (half - 1), 0, 0) } } do
				local stripe = block(tower, "Edge", spec[1], CFrame.new(spec[2] + Vector3.new(0, y + 0.05, 0)), C(255, 225, 40), M.Neon)
				stripe.CanCollide = false
				stripe.CanQuery = false
			end
		end
		-- Height sign on all four faces of the core
		for face = 0, 3 do
			local sign = block(tower, "HeightSign", Vector3.new(9, 6, 0.4), CFrame.new(0, y + 9, 0) * CFrame.Angles(0, face * math.pi / 2, 0) * CFrame.new(0, 0, -5.2), C(30, 32, 45))
			local gui = Instance.new("SurfaceGui")
			gui.Face = Enum.NormalId.Front
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = 40
			gui.Parent = sign
			local text = Instance.new("TextLabel")
			text.Size = UDim2.fromScale(1, 1)
			text.BackgroundTransparency = 1
			text.Font = Enum.Font.FredokaOne
			text.TextScaled = true
			text.TextColor3 = hue
			text.Text = string.format("FLOOR %d\n%.1fx LUCK", i, 1 + y * Tower.LuckPerStud)
			text.Parent = gui
		end
	end

	-- Lifts: one pad per floor, ground included, except the top floor
	for i = 0, #Tower.Heights - 1 do
		local y = if i == 0 then 0.6 else Tower.Heights[i]
		local z = if i == 0 then half + 8 else 0
		local x = if i == 0 then 0 else MapBuilder.LiftX(i)
		local pad = block(tower, "Lift" .. i, Vector3.new(9, 0.5, 9), CFrame.new(x, y + 0.25, z), C(60, 235, 255), M.Neon)
		pad:SetAttribute("Floor", i)
		pad.CanQuery = false
		local cost = Upgrades.Lift.Cost(i)
		Models.Label(pad, {
			{ "LIFT TO FLOOR " .. (i + 1), C(120, 245, 255) },
			{ if i == 0 then "Free" else "Unlock: " .. Format.Cash(cost) },
		}, 7)
		local prompt = Instance.new("ProximityPrompt")
		prompt.Name = "LiftPrompt"
		prompt.ActionText = "Go up"
		prompt.ObjectText = "Floor " .. (i + 1)
		prompt.HoldDuration = 0.4
		prompt.MaxActivationDistance = 9
		prompt.RequiresLineOfSight = false
		prompt.Parent = pad
	end
end

local function buildYard(map)
	local yard = folder("Yard", map)
	for i, tier in Safes do
		local x = (i - (#Safes + 1) / 2) * 13
		local stand = block(yard, tier.Id, Vector3.new(9, 1.5, 9), CFrame.new(x, 1.3, World.YardZ), C(45, 48, 62), M.Metal)
		local model = Models.Safe(tier)
		model:PivotTo(CFrame.new(x, 4.9, World.YardZ) * CFrame.Angles(0, math.pi, 0))
		model.PrimaryPart.Anchored = true
		model.Parent = stand
		Models.Label(stand, {
			{ tier.Name, tier.Color:Lerp(Color3.new(1, 1, 1), 0.35) },
			{ tier.Luck .. "x luck" },
			{ if tier.Cost == 0 then "FREE" else Format.Cash(tier.Cost), C(110, 255, 120) },
		}, 9)
		local prompt = Instance.new("ProximityPrompt")
		prompt.Name = "SafePrompt"
		prompt.ActionText = if tier.Cost == 0 then "Grab (free)" else "Buy " .. Format.Cash(tier.Cost)
		prompt.ObjectText = tier.Name
		prompt.MaxActivationDistance = 9
		prompt.RequiresLineOfSight = false
		prompt.Parent = stand
	end
end

local function buildPlots(map)
	local plots = folder("Plots", map)
	for i = 1, World.PlotCount do
		local color = PLOT_COLORS[(i - 1) % #PLOT_COLORS + 1]
		local angle = (i - 1) / World.PlotCount * math.pi * 2
		local position = Vector3.new(math.sin(angle), 0, math.cos(angle)) * World.PlotRadius
		-- -Z of the pad faces the tower
		local frame = CFrame.lookAt(position + Vector3.new(0, 0.5, 0), Vector3.new(0, 0.5, 0))
		local plot = Instance.new("Model")
		plot.Name = "Plot" .. i
		plot:SetAttribute("Index", i)
		plot.Parent = plots

		local size = World.PlotSize
		local pad = block(plot, "Pad", size, frame, color:Lerp(Color3.new(1, 1, 1), 0.25), M.SmoothPlastic)
		plot.PrimaryPart = pad
		for _, side in { -1, 1 } do
			block(plot, "Wall", Vector3.new(1.5, 9, size.Z), frame * CFrame.new(side * size.X / 2, 4.5, 0), color)
		end
		block(plot, "Wall", Vector3.new(size.X, 9, 1.5), frame * CFrame.new(0, 4.5, size.Z / 2), color)

		for slot = 1, 10 do
			local column = (slot - 1) % 5
			local row = math.floor((slot - 1) / 5)
			local pedestal = block(plot, "Slot" .. slot, Vector3.new(5, 2.5, 5), frame * CFrame.new((column - 2) * 11, 1.7, 14 - row * 15), C(245, 245, 250), M.Marble)
			pedestal:SetAttribute("Slot", slot)
		end

		local spawn = block(plot, "Spawn", Vector3.new(8, 0.4, 8), frame * CFrame.new(0, 0.6, -13), color, M.Neon)
		spawn.CanCollide = false
		local lock = block(plot, "LockPad", Vector3.new(7, 0.5, 7), frame * CFrame.new(22, 0.7, -17), C(255, 70, 70), M.Neon)
		Models.Label(lock, { { "LOCK BASE", C(255, 130, 130) }, { "Step here" } }, 5)

		local dome = block(plot, "Shield", Vector3.new(size.X + 2, 16, size.Z + 2), frame * CFrame.new(0, 8, 0), C(80, 190, 255), M.ForceField)
		dome.CanCollide, dome.CanQuery, dome.CanTouch, dome.CastShadow = false, false, false, false
		dome.Transparency = 1

		local sign = block(plot, "Sign", Vector3.new(26, 5, 1), frame * CFrame.new(0, 12, size.Z / 2), C(30, 32, 45))
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 30
		gui.Parent = sign
		local text = Instance.new("TextLabel")
		text.Name = "Text"
		text.Size = UDim2.fromScale(1, 1)
		text.BackgroundTransparency = 1
		text.Font = Enum.Font.FredokaOne
		text.TextScaled = true
		text.TextColor3 = color
		text.Text = "Empty base"
		text.Parent = gui
	end
end

local PROP_BUILDERS = {
	Car = function(model, frame, rng)
		local color = Color3.fromHSV(rng:NextNumber(), 0.7, 0.95)
		block(model, "Body", Vector3.new(6, 2, 12), frame * CFrame.new(0, 2, 0), color, M.Metal)
		block(model, "Cabin", Vector3.new(5.4, 2, 6), frame * CFrame.new(0, 4, 0.6), C(170, 220, 240), M.Glass)
		for _, x in { -3, 3 } do
			for _, z in { -3.8, 3.8 } do
				local wheel = block(model, "Wheel", Vector3.new(1, 2.2, 2.2), frame * CFrame.new(x, 1.1, z), C(30, 30, 35))
				wheel.Shape = Enum.PartType.Cylinder
			end
		end
	end,
	Stall = function(model, frame, rng)
		local color = Color3.fromHSV(rng:NextNumber(), 0.6, 1)
		block(model, "Counter", Vector3.new(9, 3, 3), frame * CFrame.new(0, 1.5, -1.5), C(165, 115, 70), M.Wood)
		for _, x in { -4, 4 } do
			block(model, "Post", Vector3.new(0.6, 7, 0.6), frame * CFrame.new(x, 3.5, 1.5), C(120, 80, 50), M.Wood)
		end
		for i = 0, 3 do
			block(model, "Awning", Vector3.new(2.5, 0.6, 7), frame * CFrame.new(-3.75 + i * 2.5, 7.2, 0) * CFrame.Angles(math.rad(-10), 0, 0), if i % 2 == 0 then color else C(250, 250, 250), M.Fabric)
		end
	end,
	Crates = function(model, frame)
		for _, spot in { Vector3.new(-2.1, 2, 0), Vector3.new(2.1, 2, 0), Vector3.new(0, 6, 0) } do
			block(model, "Crate", Vector3.new(4, 4, 4), frame * CFrame.new(spot), C(195, 145, 85), M.WoodPlanks)
		end
	end,
}

local function buildProps(map)
	local props = folder("Props", map)
	local rng = Random.new(7)
	local kinds = { "Car", "Stall", "Crates" }
	local index = 0
	for _, ring in { { 50, 8 }, { 80, 13 }, { 110, 16 } } do
		for i = 1, ring[2] do
			local angle = i / ring[2] * math.pi * 2 + ring[1]
			local position = Vector3.new(math.sin(angle), 0, math.cos(angle)) * (ring[1] + rng:NextNumber(-6, 6))
			-- Keep the yard and the way to the ground lift clear
			if not (position.Z > 25 and math.abs(position.X) < 52 and position.Z < 90) then
				index += 1
				local kind = kinds[index % #kinds + 1]
				local model = Instance.new("Model")
				model.Name = kind .. index
				PROP_BUILDERS[kind](model, CFrame.new(position + Vector3.new(0, 0.5, 0)) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0), rng)
				model.Parent = props
			end
		end
	end
end

function MapBuilder.Build()
	local map = folder("Map", nil)
	map:SetAttribute("Version", World.Version)
	buildGround(map)
	buildTower(map)
	buildYard(map)
	buildPlots(map)
	buildProps(map)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "FallbackSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 0.4, 12)
	spawn.Position = Vector3.new(0, 0.7, 100)
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Color = C(60, 235, 255)
	spawn.Parent = map
	return map
end

return MapBuilder
