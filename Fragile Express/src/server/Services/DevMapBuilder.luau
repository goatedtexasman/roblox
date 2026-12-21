--[[
	DevMapBuilder
	Greybox test map so the loop is playable in an empty Baseplate place:
	Depot with Order Board, a Slingshot and a Cannon, 3 Main Street and 3
	Suburbs Drop Zones, hay bales (SoftSurface). Only runs when
	Config.BuildDevMapIfEmpty is true and nothing is tagged "Launcher".
	Everything goes in Workspace.DevMap; delete it when the real map is in.
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local DevMapBuilder = {}

local function part(props: { [string]: any }, parent: Instance): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in props do
		(p :: any)[k] = v
	end
	p.Parent = parent
	return p
end

local function launcher(name: string, tier: string, cf: CFrame, color: Color3, parent: Instance)
	local model = Instance.new("Model")
	model.Name = name
	local base = part({ Name = "Base", Size = Vector3.new(5, 2, 5), CFrame = cf, Color = Color3.fromRGB(90, 90, 90) }, model)
	local barrelLen = if tier == "Slingshot" then 4 else 7
	part({
		Name = "Barrel",
		Size = Vector3.new(1.6, 1.6, barrelLen),
		CFrame = cf * CFrame.new(0, 2.5, 0),
		Color = color,
		CanCollide = false,
	}, model)
	model.PrimaryPart = base
	model:SetAttribute("Tier", tier)
	model.Parent = parent
	CollectionService:AddTag(model, Config.Tags.Launcher)
end

local function dropZone(name: string, zone: number, pos: Vector3, parent: Instance)
	local radius = Config.DropZone.Radius
	-- Visual pad + bullseye (cylinders lie on their side, so rotate them up).
	part({
		Name = name .. "_Pad",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, radius * 2, radius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.2, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color = if zone == 1 then Color3.fromRGB(80, 200, 120) else Color3.fromRGB(90, 150, 230),
		Material = Enum.Material.SmoothPlastic,
	}, parent)
	part({
		Name = name .. "_Bullseye",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.5, Config.DropZone.BullseyeRadius * 2, Config.DropZone.BullseyeRadius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.25, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(240, 80, 80),
		Material = Enum.Material.Neon,
	}, parent)
	-- The tagged volume: an invisible upright block, so its local axes match the world.
	local volume = part({
		Name = name,
		Size = Vector3.new(radius * 2, 1, radius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.5, 0)),
		Transparency = 1,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
	}, parent)
	volume:SetAttribute("Zone", zone)
	volume:SetAttribute("DestinationName", name)
	CollectionService:AddTag(volume, Config.Tags.DropZone)

	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(200, 40)
	gui.StudsOffset = Vector3.new(0, 6, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 400
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.Font = Enum.Font.GothamBold
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.3
	label.Text = name
	label.Parent = gui
	gui.Parent = volume
end

local function hayBale(pos: Vector3, parent: Instance)
	local bale = part({
		Name = "HayBale",
		Size = Vector3.new(4, 3, 6),
		CFrame = CFrame.new(pos + Vector3.new(0, 1.5, 0)),
		Color = Color3.fromRGB(220, 190, 90),
		Material = Enum.Material.Fabric,
	}, parent)
	CollectionService:AddTag(bale, Config.Tags.SoftSurface)
end

function DevMapBuilder.BuildIfEmpty()
	if not Config.BuildDevMapIfEmpty or #CollectionService:GetTagged(Config.Tags.Launcher) > 0 then
		return
	end
	local map = Instance.new("Folder")
	map.Name = "DevMap"
	map.Parent = workspace

	if not workspace:FindFirstChild("Baseplate") then
		part({ Name = "Ground", Size = Vector3.new(800, 2, 800), CFrame = CFrame.new(0, -1, -250), Color = Color3.fromRGB(110, 160, 90), Material = Enum.Material.Grass }, map)
	end

	-- Depot: launchers fire toward -Z.
	local depot = part({ Name = "Depot", Size = Vector3.new(40, 1, 20), CFrame = CFrame.new(0, 0.5, 12), Color = Color3.fromRGB(150, 140, 130), Material = Enum.Material.Concrete }, map)
	local board = part({ Name = "OrderBoard", Size = Vector3.new(8, 6, 1), CFrame = CFrame.new(-12, 4, 18), Color = Color3.fromRGB(60, 90, 160) }, map)
	CollectionService:AddTag(board, Config.Tags.OrderBoard)

	if not workspace:FindFirstChildWhichIsA("SpawnLocation", true) then
		local spawn = Instance.new("SpawnLocation")
		spawn.Anchored = true
		spawn.Size = Vector3.new(6, 1, 6)
		spawn.CFrame = CFrame.new(0, 1.5, 20)
		spawn.Parent = map
	end
	local _ = depot

	launcher("Slingshot", "Slingshot", CFrame.new(-6, 2, 6), Color3.fromRGB(170, 110, 60), map)
	launcher("Cannon", "Cannon", CFrame.new(6, 2, 6), Color3.fromRGB(40, 40, 40), map)

	-- Main Street (Zone 1), within Slingshot range.
	dropZone("Bakery", 1, Vector3.new(-25, 0, -45), map)
	dropZone("Post Office", 1, Vector3.new(15, 0, -75), map)
	dropZone("Town Hall", 1, Vector3.new(-10, 0, -105), map)
	-- Suburbs (Zone 2), farther out.
	dropZone("Maple House", 2, Vector3.new(40, 0, -160), map)
	dropZone("Oak House", 2, Vector3.new(-50, 0, -210), map)
	dropZone("Pine House", 2, Vector3.new(10, 0, -235), map)

	hayBale(Vector3.new(-18, 0, -45), map)
	hayBale(Vector3.new(22, 0, -75), map)
	hayBale(Vector3.new(-3, 0, -105), map)
end

return DevMapBuilder
