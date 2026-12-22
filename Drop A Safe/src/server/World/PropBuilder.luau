-- Map.Props: things to wreck, in three rings around the tower. Every prop is one Model, about
-- 13 studs across at most, and its main parts are solid so a safe smashes on top of it.
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local PropBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local BLACK = C(40, 40, 50)

local BRIGHT = { C(255, 80, 90), C(255, 150, 40), C(255, 215, 60), C(80, 210, 110), C(60, 175, 255), C(165, 105, 255), C(255, 120, 190) }

local function pick(rng)
	return BRIGHT[rng:NextInteger(1, #BRIGHT)]
end

local function wheels(model, frame, x, z)
	for _, side in { -1, 1 } do
		for _, fore in { -1, 1 } do
			Kit.Wheel(model, "Wheel", 1.2, 2.6, frame * CFrame.new(side * x, 1.3, fore * z), BLACK)
		end
	end
end

local function car(model, frame, color)
	Kit.Solid(Kit.Block(model, "Body", V(6, 2.2, 12), frame * CFrame.new(0, 2.2, 0), color))
	Kit.Solid(Kit.Block(model, "Cabin", V(5.2, 2, 6), frame * CFrame.new(0, 4.3, 0.8), C(185, 230, 250)))
	Kit.Block(model, "Roof", V(5.6, 0.6, 6.4), frame * CFrame.new(0, 5.5, 0.8), color)
	wheels(model, frame, 2.9, 3.8)
	Kit.Block(model, "Bumper", V(6.4, 0.8, 0.8), frame * CFrame.new(0, 1.5, -6.1), WHITE)
	for _, x in { -2, 2 } do
		Kit.Ball(model, "Headlight", 1.3, frame * CFrame.new(x, 2.5, -5.8), C(255, 245, 180), M.Neon)
	end
end

-- frame: on the ground, -Z is the front
local BUILDERS = {
	{ "Car", function(model, frame, rng)
		car(model, frame, pick(rng))
	end },
	{ "Stall", function(model, frame, rng)
		local color = pick(rng)
		Kit.Solid(Kit.Block(model, "Counter", V(9, 3, 3), frame * CFrame.new(0, 1.5, -1.5), C(190, 130, 75), M.WoodPlanks))
		for _, x in { -4, 4 } do
			Kit.Solid(Kit.Block(model, "Post", V(0.7, 7, 0.7), frame * CFrame.new(x, 3.5, 1.5), C(135, 90, 55), M.Wood))
		end
		for i = 0, 3 do
			Kit.Solid(Kit.Block(model, "Awning", V(2.5, 0.6, 7), frame * CFrame.new(-3.75 + i * 2.5, 7.2, 0) * CFrame.Angles(math.rad(-10), 0, 0), if i % 2 == 0 then color else WHITE))
		end
		for i = -1, 1 do
			Kit.Ball(model, "Fruit", 1.7, frame * CFrame.new(i * 2.6, 3.6, -1.5), BRIGHT[i + 3])
		end
	end },
	{ "Crates", function(model, frame)
		for i, spot in { V(-2.1, 2, 0), V(2.1, 2, 0), V(0, 6, 0) } do
			Kit.Solid(Kit.Block(model, "Crate", V(4, 4, 4), frame * CFrame.new(spot) * CFrame.Angles(0, i * 0.1 - 0.2, 0), C(215, 155, 85), M.WoodPlanks))
			Kit.Block(model, "Strap", V(4.15, 0.8, 4.15), frame * CFrame.new(spot) * CFrame.Angles(0, i * 0.1 - 0.2, 0), C(150, 100, 55))
		end
	end },
	{ "IceCreamVan", function(model, frame)
		Kit.Solid(Kit.Block(model, "Body", V(6.6, 5.4, 9), frame * CFrame.new(0, 4, 1.5), C(255, 245, 220)))
		Kit.Solid(Kit.Block(model, "Nose", V(6.6, 2.8, 3), frame * CFrame.new(0, 2.7, -4.5), C(255, 150, 195)))
		Kit.Block(model, "Stripe", V(6.8, 1.2, 9.1), frame * CFrame.new(0, 2.4, 1.5), C(255, 150, 195))
		Kit.Block(model, "Windscreen", V(5.6, 2.2, 0.3), frame * CFrame.new(0, 5.2, -3.1), C(150, 215, 245))
		Kit.Block(model, "Hatch", V(0.3, 2.4, 5), frame * CFrame.new(3.4, 4.8, 2), C(90, 70, 90))
		wheels(model, frame, 3.1, 3.6)
		Kit.Triangle(model, "Cone", 2.4, 3, 1.4, frame * CFrame.new(0, 8.2, 1.5), C(225, 160, 85), nil, true)
		Kit.Ball(model, "Scoop", 3, frame * CFrame.new(0, 10.4, 1.5), C(255, 150, 195))
		Kit.Ball(model, "Cherry", 1, frame * CFrame.new(0, 12, 1.5), C(230, 40, 60))
	end },
	{ "PortaLoo", function(model, frame)
		Kit.Solid(Kit.Block(model, "Cabin", V(4.4, 8, 4.4), frame * CFrame.new(0, 4, 0), C(60, 165, 235)))
		Kit.Block(model, "Roof", V(5, 0.8, 5), frame * CFrame.new(0, 8.4, 0), WHITE)
		local door = Kit.Block(model, "Door", V(3.2, 6.4, 0.3), frame * CFrame.new(0, 3.7, -2.2), C(35, 120, 195))
		Kit.Text(door, Enum.NormalId.Front, "WC", WHITE, 20)
		Kit.Ball(model, "Handle", 0.6, frame * CFrame.new(1.2, 3.6, -2.5), WHITE)
	end },
	{ "Taxi", function(model, frame)
		car(model, frame, C(255, 205, 40))
		Kit.Block(model, "Checks", V(6.1, 0.6, 9), frame * CFrame.new(0, 2.6, 0), BLACK)
		local sign = Kit.Block(model, "TaxiSign", V(3, 1.2, 1.2), frame * CFrame.new(0, 6.4, 0.8), WHITE)
		Kit.Text(sign, Enum.NormalId.Front, "TAXI", BLACK, 40)
	end },
	{ "VendingMachines", function(model, frame)
		for i, color in { C(235, 55, 70), C(50, 130, 240) } do
			local at = frame * CFrame.new(i * 4.6 - 6.9, 0, 0)
			Kit.Solid(Kit.Block(model, "Machine", V(4.2, 7.4, 3.6), at * CFrame.new(0, 3.7, 0), color))
			Kit.Block(model, "Window", V(2.6, 4, 0.3), at * CFrame.new(-0.4, 4.6, -1.8), C(210, 245, 255), M.Neon)
			Kit.Block(model, "Tray", V(2.8, 0.9, 0.4), at * CFrame.new(-0.2, 1.2, -1.8), BLACK)
			local top = Kit.Block(model, "Label", V(3.8, 0.9, 0.3), at * CFrame.new(0, 7, -1.85), WHITE)
			Kit.Text(top, Enum.NormalId.Front, if i == 1 then "FIZZ" else "SNAX", color, 40)
		end
	end },
	{ "Piano", function(model, frame)
		Kit.Solid(Kit.Block(model, "Case", V(8, 5, 2.4), frame * CFrame.new(0, 2.5, 0.8), C(125, 70, 45)))
		Kit.Solid(Kit.Block(model, "Shelf", V(8, 1, 2.2), frame * CFrame.new(0, 2.8, -1.4), C(105, 58, 38)))
		Kit.Block(model, "Keys", V(7.2, 0.3, 1.6), frame * CFrame.new(0, 3.35, -1.5), WHITE)
		for i = 0, 4 do
			Kit.Block(model, "BlackKey", V(0.5, 0.35, 1), frame * CFrame.new(-2.8 + i * 1.4, 3.5, -1.2), BLACK)
		end
		Kit.Block(model, "Lid", V(8.4, 0.5, 2.8), frame * CFrame.new(0, 5.2, 0.8), C(105, 58, 38))
		Kit.Solid(Kit.Cylinder(model, "Stool", 2, 2.2, frame * CFrame.new(0, 1, -4.4), C(225, 60, 70)))
	end },
	{ "Barrels", function(model, frame, rng)
		for _, spot in { V(-1.8, 2.1, 0.8), V(1.8, 2.1, 0.8), V(0, 2.1, -2.2), V(0, 6.3, 0) } do
			Kit.Solid(Kit.Cylinder(model, "Barrel", 4.2, 3.2, frame * CFrame.new(spot), pick(rng)))
			Kit.Cylinder(model, "Band", 0.6, 3.4, frame * CFrame.new(spot), WHITE)
		end
	end },
	{ "PhoneBox", function(model, frame)
		Kit.Solid(Kit.Block(model, "Box", V(4, 8.6, 4), frame * CFrame.new(0, 4.3, 0), C(225, 45, 55)))
		Kit.Block(model, "Glass", V(2.8, 5.6, 4.15), frame * CFrame.new(0, 4.3, 0), C(190, 230, 245))
		Kit.Block(model, "Glass", V(4.15, 5.6, 2.8), frame * CFrame.new(0, 4.3, 0), C(190, 230, 245))
		for _, y in { 3.4, 5.2 } do
			Kit.Block(model, "Bar", V(4.3, 0.4, 4.3), frame * CFrame.new(0, y, 0), C(225, 45, 55))
		end
		Kit.Block(model, "Cap", V(4.6, 0.8, 4.6), frame * CFrame.new(0, 8.9, 0), C(195, 35, 45))
	end },
	{ "Skip", function(model, frame, rng)
		Kit.Solid(Kit.Block(model, "Bin", V(10, 4.4, 5.4), frame * CFrame.new(0, 2.6, 0), C(65, 170, 95)))
		Kit.Block(model, "Rim", V(10.6, 0.8, 6), frame * CFrame.new(0, 4.6, 0), C(45, 130, 75))
		for i = 0, 2 do
			Kit.Block(model, "Rib", V(0.7, 3.6, 5.8), frame * CFrame.new(-3.4 + i * 3.4, 2.4, 0), C(45, 130, 75))
			Kit.Ball(model, "RubbishBag", 3, frame * CFrame.new(-3 + i * 3, 5.1, rng:NextNumber(-0.8, 0.8)), if i == 1 then WHITE else C(70, 70, 85))
		end
	end },
	{ "HotDogStand", function(model, frame)
		Kit.Solid(Kit.Block(model, "Cart", V(7, 3.4, 3.6), frame * CFrame.new(0, 2.6, 0), C(255, 205, 60)))
		Kit.Block(model, "Trim", V(7.4, 0.6, 4), frame * CFrame.new(0, 4.4, 0), C(225, 55, 55))
		for _, x in { -2.2, 2.2 } do
			Kit.Wheel(model, "Wheel", 4, 2.2, frame * CFrame.new(x, 1.1, 0) * CFrame.Angles(0, math.pi / 2, 0), BLACK)
		end
		Kit.Cylinder(model, "Pole", 4, 0.4, frame * CFrame.new(-2, 6.6, 0), WHITE)
		-- Giant hot dog
		local dog = frame * CFrame.new(0, 9.4, 0)
		Kit.Wheel(model, "Bun", 7, 2.8, dog * CFrame.new(0, -0.3, 0), C(235, 175, 100))
		Kit.Wheel(model, "Sausage", 8, 1.7, dog * CFrame.new(0, 0.9, 0), C(205, 85, 60))
		for _, x in { -4, 4 } do
			Kit.Ball(model, "SausageEnd", 1.7, dog * CFrame.new(x, 0.9, 0), C(205, 85, 60))
		end
		Kit.Block(model, "Mustard", V(6.6, 0.3, 0.5), dog * CFrame.new(0, 1.8, 0), C(255, 220, 50))
	end },
}

-- Is a spot on the straight walk between the tower and a base?
local function onLane(position)
	for i = 1, World.PlotCount do
		local angle = Kit.PlotAngle(i)
		local direction = V(math.sin(angle), 0, math.cos(angle))
		if position:Dot(direction) > 0 and position:Cross(direction).Magnitude < 13 then
			return true
		end
	end
	return false
end

function PropBuilder.Build(map)
	local props = Kit.Folder("Props", map)
	local rng = Random.new(7)
	local index = 0
	for _, ring in { { 52, 8 }, { 80, 13 }, { 110, 16 } } do
		for i = 1, ring[2] do
			local angle = i / ring[2] * math.pi * 2 + ring[1]
			local radius = ring[1] + rng:NextNumber(-5, 5)
			local position = V(math.sin(angle), 0, math.cos(angle)) * radius
			-- Slide sideways off the walk to a base
			local tries = 0
			while ring[1] > 60 and onLane(position) and tries < 12 do
				angle += 3 / radius
				tries += 1
				position = V(math.sin(angle), 0, math.cos(angle)) * radius
			end
			-- Keep the yard and the way to the ground lift clear
			if not (position.Z > 25 and math.abs(position.X) < 56 and position.Z < 100) then
				index += 1
				local builder = BUILDERS[(index * 5) % #BUILDERS + 1]
				local model = Instance.new("Model")
				model.Name = builder[1] .. index
				builder[2](model, CFrame.new(position + V(0, 0.5, 0)) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0), rng)
				model.Parent = props
			end
		end
	end
end

return PropBuilder
