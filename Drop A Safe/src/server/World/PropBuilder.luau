-- Map.Props: things to wreck, in three rings around the tower. Every prop is one Model, about
-- 13 studs across at most, and has solid hulls so a safe smashes on top of it.
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local PropBuilder = {}
local V = Vector3.new

-- Each entry is one kind of prop: the Blender pieces to choose from, front to -Z
local KINDS = {
	{ "CarRed", "CarBlue", "CarPurple" },
	{ "StallRed", "StallGreen" },
	{ "Crates" },
	{ "IceCreamVan" },
	{ "PortaLoo" },
	{ "Taxi" },
	{ "VendingMachines" },
	{ "PropPiano" },
	{ "Barrels" },
	{ "PhoneBox" },
	{ "Skip" },
	{ "HotDogStand" },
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
				local kind = KINDS[(index * 5) % #KINDS + 1]
				local piece = kind[index % #kind + 1]
				local place = CFrame.new(position + V(0, 0.5, 0)) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0)
				local model = Instance.new("Model")
				model.Name = piece .. index
				Kit.Piece(model, piece, place)
				if piece == "Taxi" then
					local sign = Kit.Block(model, "TaxiSign", V(3, 1.2, 0.2), place * CFrame.new(0, 6.6, -1.5), Color3.fromRGB(250, 250, 250))
					Kit.Text(sign, Enum.NormalId.Front, "TAXI", Color3.fromRGB(40, 40, 50), 40)
				end
				model.Parent = props
			end
		end
	end
end

return PropBuilder
