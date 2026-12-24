-- The gray-block test map. Buildings are what the ball can crash into.
local Config = require(game:GetService("ReplicatedStorage").Shared.Config)

local MapBuilder = {}

local function block(parent, name, size, position, shade)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.Position = position
	part.Color = Color3.fromRGB(shade, shade, shade)
	part.Material = Enum.Material.SmoothPlastic
	part.TopSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function folder(name, parent)
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

-- x, z, width, depth, height
local BUILDINGS = {
	{ -170, 90, 30, 30, 30 }, { -60, 80, 24, 40, 24 }, { 50, 95, 40, 24, 36 }, { 165, 85, 28, 28, 28 },
	{ -110, -10, 36, 36, 42 }, { 10, 0, 30, 30, 20 }, { 115, -20, 24, 50, 40 },
	{ -185, -110, 44, 26, 34 }, { -35, -105, 26, 26, 46 }, { 80, -120, 50, 30, 30 }, { 190, -100, 30, 30, 44 },
}

local function sign(part, text, height)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(170, 26)
	gui.StudsOffsetWorldSpace = Vector3.new(0, height, 0)
	gui.MaxDistance = 260
	gui.AlwaysOnTop = true
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBlack
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0
	label.Text = text
	label.Parent = gui
	gui.Parent = part
end

local function prompt(part, name, action, range)
	local made = Instance.new("ProximityPrompt")
	made.Name = name
	made.ActionText = action
	made.MaxActivationDistance = range
	made.RequiresLineOfSight = false
	made.HoldDuration = 0
	made.Parent = part
end

local SHIRTS = { uncle = { 190, 80, 60 }, mechanic = { 60, 100, 170 }, mags = { 150, 80, 180 }, painter = { 70, 160, 110 } }

local function person(parent, id, x, z)
	local story = require(game:GetService("ReplicatedStorage").Shared.Story)[id]
	local model = folder(id, parent)
	local legs = block(model, "Legs", Vector3.new(2, 2, 1), Vector3.new(x, 1, z), 60)
	local body = block(model, "Body", Vector3.new(2.4, 2.4, 1.2), Vector3.new(x, 3.2, z), 0)
	body.Color = Color3.fromRGB(table.unpack(SHIRTS[id]))
	local head = block(model, "Head", Vector3.new(1.6, 1.6, 1.6), Vector3.new(x, 5.2, z), 0)
	head.Color = Color3.fromRGB(230, 185, 140)
	legs.CanCollide = true
	sign(head, story.name, 2.4)
	prompt(body, "Talk", "Talk", 12)
	body:SetAttribute("Person", id)
end

local function airfield(map)
	local field = folder("Airfield", map)
	block(field, "Runway", Vector3.new(420, 0.2, 14), Vector3.new(0, 0.1, 232), 70)
	local people = folder("People", field)
	for id, at in Config.People do
		-- A small hangar behind each of them
		local x, z = at[1], at[2]
		block(field, "Back", Vector3.new(30, 14, 1), Vector3.new(x, 7, z + 15), 130)
		block(field, "Side", Vector3.new(1, 14, 18), Vector3.new(x - 15, 7, z + 6), 140)
		block(field, "Side", Vector3.new(1, 14, 18), Vector3.new(x + 15, 7, z + 6), 140)
		block(field, "Roof", Vector3.new(32, 1, 20), Vector3.new(x, 14.5, z + 6), 100)
		person(people, id, x, z)
	end
end

function MapBuilder.Build()
	local map = folder("Map", nil)
	local size = Config.HalfSize * 2 + 40
	block(map, "Ground", Vector3.new(size, 4, size), Vector3.new(0, -2, 0), 110)

	local buildings = folder("Buildings", map)
	for _, b in BUILDINGS do
		block(buildings, "Building", Vector3.new(b[3], b[5], b[4]), Vector3.new(b[1], b[5] / 2, b[2]), 165)
	end

	local yards = folder("Yards", map)
	for i, x in Config.Yards do
		local pad = block(yards, "Yard" .. i, Vector3.new(0.4, Config.YardRadius * 2, Config.YardRadius * 2), Vector3.new(x, 0.2, Config.YardZ), 200)
		pad.Shape = Enum.PartType.Cylinder
		pad.Orientation = Vector3.new(0, 0, 90)
		-- Where you climb back in
		local door = block(yards, "Door" .. i, Vector3.new(2, 2, 2), Vector3.new(x, 2, Config.YardZ + 8), 200)
		door.Transparency = 1
		door.CanCollide = false
		door:SetAttribute("Yard", i)
		prompt(door, "Fly", "Fly", 14)
	end
	airfield(map)
	return map
end

return MapBuilder
