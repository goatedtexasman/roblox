--[[
	MapBuilder
	Greybox map for the MVP: the Depot hub, Zone 1 Main Street and Zone 2
	Suburbs. Built at server start into Workspace.FragileMap when
	Config.BuildMapIfEmpty is true and nothing in the place is tagged
	"Launcher". A hand-built map with the same tags replaces it.

	Layout (studs, relative to ORIGIN; launchers fire toward -Z):
	  Depot       spawn, Order Board, 2 training Slingshots, the Cannon next to them
	  Hay Field   tutorial-only pad 64 studs ahead-left of Slingshot 1
	  Main Street 6 pads 40 to 105 studs out, shops with soft awnings, hay bales
	  Suburbs     5 houses behind a hedge with a Zone 2 gate; Maple and Birch
	              are 110 to 150 studs from Slingshot 2, the rest need the Cannon
	  Relay       2 Relay Slingshots with catch spots for catch-and-relay combos

	Every Drop Zone pad is a SoftSurface crash mat with a 1.5-stud soft lip so
	packages stop inside the radius (zone review, 2026-12-21). Each pad has a
	hidden Beacon the client lights up for the active order.
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local MapBuilder = {}

-- Offset so the map clears the Baseplate template's own SpawnLocation at 0,0,0.
local ORIGIN = Vector3.new(-150, 0, 0)
local GROUND = 0.2 -- top of the town's ground plates

local function P(x: number, z: number, y: number?): Vector3
	return ORIGIN + Vector3.new(x, y or 0, z)
end

local COLORS = {
	Asphalt = Color3.fromRGB(70, 72, 78),
	Sidewalk = Color3.fromRGB(190, 185, 175),
	Grass = Color3.fromRGB(105, 170, 85),
	Hay = Color3.fromRGB(225, 192, 90),
	Mat1 = Color3.fromRGB(80, 200, 120),
	Mat2 = Color3.fromRGB(90, 150, 235),
	MatTutorial = Color3.fromRGB(240, 200, 80),
	Lip = Color3.fromRGB(255, 150, 40),
	Hedge = Color3.fromRGB(60, 125, 60),
	Fence = Color3.fromRGB(245, 245, 240),
	Pool = Color3.fromRGB(80, 180, 240),
}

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

local function soft(p: BasePart): BasePart
	CollectionService:AddTag(p, Config.Tags.SoftSurface)
	return p
end

-- Drop Zone crash mats are softer than hay (zone review, 2026-12-21).
local function crashMat(p: BasePart): BasePart
	soft(p)
	p:SetAttribute("SoftMultiplier", Config.Damage.CrashMatMultiplier)
	return p
end

local function folder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function billboard(text: string, adornee: BasePart, offsetY: number, color: Color3?, maxDistance: number?)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Label"
	gui.Size = UDim2.fromOffset(220, 44)
	gui.StudsOffset = Vector3.new(0, offsetY, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = maxDistance or 450
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.Font = Enum.Font.FredokaOne
	label.TextColor3 = color or Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.2
	label.Text = text
	label.Parent = gui
	gui.Parent = adornee
	return gui
end

---------------------------------------------------------------------------
-- Launchers
---------------------------------------------------------------------------
local function launcher(name: string, tier: string, cf: CFrame, parent: Instance, attrs: { [string]: any }?)
	local model = Instance.new("Model")
	model.Name = name
	local isCannon = tier == "Cannon"
	local base = part({
		Name = "Base",
		Size = if isCannon then Vector3.new(7, 2, 7) else Vector3.new(5, 2, 5),
		CFrame = cf,
		Color = if tier == "Relay" then Color3.fromRGB(70, 130, 200) else Color3.fromRGB(95, 95, 100),
		Material = Enum.Material.Metal,
	}, model)
	local barrelLen = if isCannon then 8 else 4
	part({
		Name = "Barrel",
		Shape = if isCannon then Enum.PartType.Block else Enum.PartType.Block,
		Size = if isCannon then Vector3.new(2.6, 2.6, barrelLen) else Vector3.new(1.6, 1.6, barrelLen),
		CFrame = cf * CFrame.new(0, if isCannon then 3 else 2.5, 0),
		Color = if isCannon then Color3.fromRGB(35, 35, 40) elseif tier == "Relay" then Color3.fromRGB(120, 190, 255) else Color3.fromRGB(170, 110, 60),
		Material = if isCannon then Enum.Material.Metal else Enum.Material.Wood,
		CanCollide = false,
	}, model)
	if tier ~= "Cannon" then
		-- Slingshot fork, decorative.
		for _, x in { -1.6, 1.6 } do
			part({ Name = "Fork", Size = Vector3.new(0.5, 3.5, 0.5), CFrame = cf * CFrame.new(x, 2.75, -2), Color = Color3.fromRGB(130, 85, 45), Material = Enum.Material.Wood, CanCollide = false }, model)
		end
	else
		for _, x in { -3, 3 } do
			part({ Name = "Wheel", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.8, 4, 4), CFrame = cf * CFrame.new(x, 1, 1), Color = Color3.fromRGB(110, 70, 40), Material = Enum.Material.Wood, CanCollide = false }, model)
		end
	end
	-- Pedestal down to the floor when the base is raised (Depot launchers sit at
	-- y 6 over a floor at y 1). Inside the model, so packages ignore it.
	local floorY = ORIGIN.Y + 1
	local baseBottom = cf.Position.Y - base.Size.Y / 2
	if baseBottom - floorY > 0.5 then
		local h = baseBottom - floorY
		part({
			Name = "Pedestal",
			Size = Vector3.new(base.Size.X - 1, h, base.Size.Z - 1),
			CFrame = cf * CFrame.new(0, -base.Size.Y / 2 - h / 2, 0),
			Color = Color3.fromRGB(120, 115, 110),
			Material = Enum.Material.Concrete,
		}, model)
	end
	model.PrimaryPart = base
	model:SetAttribute("Tier", tier)
	for k, v in attrs or {} do
		model:SetAttribute(k, v)
	end
	model.Parent = parent
	CollectionService:AddTag(model, Config.Tags.Launcher)
	return model
end

-- Base CFrame at `pos` whose -Z faces `target` (level).
local function facing(pos: Vector3, target: Vector3): CFrame
	return CFrame.lookAt(pos, Vector3.new(target.X, pos.Y, target.Z))
end

---------------------------------------------------------------------------
-- Drop Zone pads: soft crash mat + soft lip + bullseye + hidden beacon
---------------------------------------------------------------------------
local function pad(name: string, zone: number, x: number, z: number, parent: Instance, opts: { Radius: number?, Tutorial: boolean? }?)
	opts = opts or {}
	local radius = opts.Radius or Config.DropZone.Radius
	local pos = P(x, z, GROUND)
	local model = Instance.new("Model")
	model.Name = name
	local matColor = if opts.Tutorial then COLORS.MatTutorial elseif zone == 1 then COLORS.Mat1 else COLORS.Mat2

	crashMat(part({
		Name = "CrashMat",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.6, radius * 2, radius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.3, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color = matColor,
		Material = Enum.Material.Fabric,
	}, model))
	crashMat(part({
		Name = "Bullseye",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.7, Config.DropZone.BullseyeRadius * 2, Config.DropZone.BullseyeRadius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.32, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(240, 70, 70),
		Material = Enum.Material.Neon,
	}, model))
	-- Lip: a ring of soft bumpers just outside the radius.
	local segments = 20
	local ringR = radius + 0.4
	local segLen = 2 * math.pi * ringR / segments + 0.35
	for i = 1, segments do
		local a = (i / segments) * math.pi * 2
		local c = CFrame.new(pos + Vector3.new(math.cos(a) * ringR, 0.75, math.sin(a) * ringR)) * CFrame.Angles(0, -a + math.pi / 2, 0)
		crashMat(part({ Name = "Lip", Size = Vector3.new(segLen, 1.5, 0.7), CFrame = c, Color = COLORS.Lip, Material = Enum.Material.Fabric }, model))
	end

	local volume = part({
		Name = "Zone",
		Size = Vector3.new(radius * 2, 1, radius * 2),
		CFrame = CFrame.new(pos + Vector3.new(0, 0.5, 0)),
		Transparency = 1,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
	}, model)
	volume:SetAttribute("Zone", zone)
	volume:SetAttribute("DestinationName", name)
	if opts.Radius then
		volume:SetAttribute("Radius", opts.Radius)
	end
	if opts.Tutorial then
		volume:SetAttribute("TutorialOnly", true)
		for _, d in model:GetDescendants() do
			if d:GetAttribute("SoftMultiplier") then
				d:SetAttribute("SoftMultiplier", Config.Damage.TutorialMatMultiplier)
			end
		end
	end
	CollectionService:AddTag(volume, Config.Tags.DropZone)
	billboard(name, volume, 7, nil, 500)

	-- Tall beacon, lit by MapClient for the crew's active order.
	part({
		Name = "Beacon",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(120, 3, 3),
		CFrame = CFrame.new(pos + Vector3.new(0, 60, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(255, 220, 80),
		Material = Enum.Material.Neon,
		Transparency = 1,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		CastShadow = false,
	}, volume)
	model.Parent = parent
	return volume
end

local function hayBale(x: number, z: number, parent: Instance, rotY: number?)
	soft(part({
		Name = "HayBale",
		Size = Vector3.new(4, 3, 6),
		CFrame = CFrame.new(P(x, z, GROUND + 1.5)) * CFrame.Angles(0, math.rad(rotY or 0), 0),
		Color = COLORS.Hay,
		Material = Enum.Material.Fabric,
	}, parent))
end

---------------------------------------------------------------------------
-- Buildings
---------------------------------------------------------------------------
-- A shop whose front faces +Z (toward the Depot) unless rotY says otherwise.
local function shop(name: string, x: number, z: number, w: number, h: number, color: Color3, parent: Instance, rotY: number?)
	local m = Instance.new("Model")
	m.Name = name
	local cf = CFrame.new(P(x, z, GROUND)) * CFrame.Angles(0, math.rad(rotY or 0), 0)
	local body = part({ Name = "Body", Size = Vector3.new(w, h, 14), CFrame = cf * CFrame.new(0, h / 2, 0), Color = color, Material = Enum.Material.Brick }, m)
	part({ Name = "Roof", Size = Vector3.new(w + 1, 1, 15), CFrame = cf * CFrame.new(0, h + 0.5, 0), Color = Color3.fromRGB(60, 60, 70) }, m)
	-- Soft striped awning over the door (SoftSurface).
	soft(part({
		Name = "Awning",
		Size = Vector3.new(w - 2, 0.4, 5),
		CFrame = cf * CFrame.new(0, h * 0.45, 9.2) * CFrame.Angles(math.rad(-20), 0, 0),
		Color = Color3.fromRGB(235, 90, 90),
		Material = Enum.Material.Fabric,
	}, m))
	part({ Name = "Door", Size = Vector3.new(4, 7, 0.4), CFrame = cf * CFrame.new(0, 3.5, 7.1), Color = Color3.fromRGB(90, 60, 40) }, m)
	local sign = Instance.new("SurfaceGui")
	sign.Face = Enum.NormalId.Front
	sign.CanvasSize = Vector2.new(400, 100)
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 0.3)
	t.Position = UDim2.fromScale(0, 0.05)
	t.BackgroundTransparency = 1
	t.TextScaled = true
	t.Font = Enum.Font.FredokaOne
	t.TextColor3 = Color3.new(1, 1, 1)
	t.TextStrokeTransparency = 0
	t.Text = name
	t.Parent = sign
	-- Body's Front face is -Z; the shop faces +Z, so use Back.
	sign.Face = Enum.NormalId.Back
	sign.Parent = body
	m.Parent = parent
	return m
end

local function house(name: string, x: number, z: number, color: Color3, parent: Instance, rotY: number?)
	local m = Instance.new("Model")
	m.Name = name
	local cf = CFrame.new(P(x, z, 0)) * CFrame.Angles(0, math.rad(rotY or 0), 0)
	part({ Name = "Walls", Size = Vector3.new(18, 10, 14), CFrame = cf * CFrame.new(0, 5, 0), Color = color, Material = Enum.Material.WoodPlanks }, m)
	for _, side in { -1, 1 } do
		local wedge = Instance.new("WedgePart")
		wedge.Anchored = true
		wedge.Size = Vector3.new(19, 5, 8)
		wedge.CFrame = cf * CFrame.new(0, 12.5, side * 3.75) * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0)
		wedge.Color = Color3.fromRGB(150, 60, 50)
		wedge.Material = Enum.Material.Slate
		wedge.Parent = m
	end
	part({ Name = "Door", Size = Vector3.new(4, 7, 0.4), CFrame = cf * CFrame.new(0, 3.5, 7.1), Color = Color3.fromRGB(255, 255, 255) }, m)
	m.Parent = parent
	return m
end

-- Picket fence from a to b (hard: a hazard, not soft).
local function fence(ax: number, az: number, bx: number, bz: number, parent: Instance, height: number?, color: Color3?, nameOverride: string?)
	local a, b = P(ax, az), P(bx, bz)
	local h = height or 3
	local len = (b - a).Magnitude
	return part({
		Name = nameOverride or "Fence",
		Size = Vector3.new(0.5, h, len),
		CFrame = CFrame.lookAt((a + b) / 2 + Vector3.new(0, h / 2, 0), b + Vector3.new(0, h / 2, 0)),
		Color = color or COLORS.Fence,
		Material = Enum.Material.WoodPlanks,
	}, parent)
end

local function pool(x: number, z: number, parent: Instance)
	-- Backyard pool: soft water you can land in, inside a low rim.
	soft(part({ Name = "PoolWater", Size = Vector3.new(14, 1, 9), CFrame = CFrame.new(P(x, z, 0.6)), Color = COLORS.Pool, Material = Enum.Material.Glass, Transparency = 0.25 }, parent))
	for _, d in { { 0, 4.9, 15, 0.8 }, { 0, -4.9, 15, 0.8 }, { 7.4, 0, 0.8, 10.6 }, { -7.4, 0, 0.8, 10.6 } } do
		part({ Name = "PoolRim", Size = Vector3.new(d[3], 1.6, d[4]), CFrame = CFrame.new(P(x + d[1], z + d[2], 0.8)), Color = Color3.fromRGB(230, 230, 230) }, parent)
	end
end

local function lamp(x: number, z: number, parent: Instance)
	part({ Name = "LampPost", Size = Vector3.new(0.6, 12, 0.6), CFrame = CFrame.new(P(x, z, 6)), Color = Color3.fromRGB(40, 40, 45), Material = Enum.Material.Metal }, parent)
	local head = part({ Name = "LampHead", Size = Vector3.new(1.6, 1, 1.6), CFrame = CFrame.new(P(x, z, 12.5)), Color = Color3.fromRGB(255, 240, 200), Material = Enum.Material.Neon }, parent)
	local light = Instance.new("PointLight")
	light.Range = 16
	light.Brightness = 1.5
	light.Parent = head
end

---------------------------------------------------------------------------
-- Build
---------------------------------------------------------------------------
function MapBuilder.BuildIfEmpty()
	if not Config.BuildMapIfEmpty or #CollectionService:GetTagged(Config.Tags.Launcher) > 0 then
		return
	end
	local map = folder("FragileMap", workspace)

	if not workspace:FindFirstChild("Baseplate") then
		part({ Name = "Ground", Size = Vector3.new(1200, 2, 1200), CFrame = CFrame.new(ORIGIN + Vector3.new(0, -1, -150)), Color = COLORS.Grass, Material = Enum.Material.Grass }, map)
	end

	-------------------------------------------------------------- Depot
	local depot = folder("Depot", map)
	part({ Name = "DepotFloor", Size = Vector3.new(72, 1, 28), CFrame = CFrame.new(P(0, 12, 0.5)), Color = Color3.fromRGB(150, 140, 130), Material = Enum.Material.Concrete }, depot)
	part({ Name = "DepotBackWall", Size = Vector3.new(72, 14, 2), CFrame = CFrame.new(P(0, 27, 7)), Color = Color3.fromRGB(200, 120, 50), Material = Enum.Material.Brick }, depot)
	local sign = part({ Name = "DepotSign", Size = Vector3.new(30, 4, 1), CFrame = CFrame.new(P(0, 25.5, 16)), Color = Color3.fromRGB(255, 170, 35) }, depot)
	billboard("FRAGILE EXPRESS DEPOT", sign, 0, Color3.new(1, 1, 1), 300)

	-- Other spawns (e.g. the Baseplate template's) would drop players outside the map.
	for _, d in workspace:GetDescendants() do
		if d:IsA("SpawnLocation") then
			d.Enabled = false
		end
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "DepotSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(8, 1, 8)
	-- Face -Z, toward the launchers and town.
	spawn.CFrame = CFrame.new(P(-15, 20, 1.5))
	spawn.Color = Color3.fromRGB(255, 170, 35)
	spawn.Material = Enum.Material.SmoothPlastic
	spawn.Duration = 0
	spawn.Neutral = true
	spawn.Parent = depot

	local board = part({ Name = "OrderBoard", Size = Vector3.new(10, 7, 1), CFrame = CFrame.new(P(20, 18, 4.5)), Color = Color3.fromRGB(60, 90, 160) }, depot)
	billboard("ORDER BOARD", board, 5, Color3.fromRGB(255, 220, 80), 200)
	CollectionService:AddTag(board, Config.Tags.OrderBoard)

	-- Two training Slingshots (OnboardingFlow) and the Cannon right next to them.
	launcher("Slingshot 1", "Slingshot", CFrame.new(P(-22, 6, 2)), depot, { Onboarding = true })
	launcher("Slingshot 2", "Slingshot", CFrame.new(P(-8, 6, 2)), depot, { Onboarding = true })
	local cannon = launcher("Cannon", "Cannon", CFrame.new(P(6, 6, 2)), depot)
	billboard("CANNON", cannon.PrimaryPart :: BasePart, 6, Color3.fromRGB(255, 200, 80), 120)

	-------------------------------------------------------------- Hay Field (tutorial)
	local hay = folder("HayField", map)
	part({ Name = "HayFieldGround", Size = Vector3.new(34, 0.26, 34), CFrame = CFrame.new(P(-48, -56, 0.13)), Color = Color3.fromRGB(200, 180, 100), Material = Enum.Material.Grass }, hay)
	-- Zone review: moved from (-36, -52), where the Bakery building cut into the pad.
	-- Playtest 2026-12-21: at (-38, -58) the Bakery shop roof blocked the tutorial
	-- shot from Slingshot 1, so it sits 10 studs further west (6 studs of clearance).
	pad("Hay Field", 1, -48, -56, hay, { Radius = 10, Tutorial = true })
	for _, b in { { -62, -50, 90 }, { -62, -62, 90 }, { -34, -62, 90 }, { -48, -72, 0 }, { -54, -72, 0 }, { -42, -72, 0 } } do
		hayBale(b[1], b[2], hay, b[3])
	end

	-------------------------------------------------------------- Zone 1: Main Street
	local main = folder("MainStreet", map)
	part({ Name = "MainStreetGround", Size = Vector3.new(70, 0.2, 130), CFrame = CFrame.new(P(-5, -80, 0.1)), Color = COLORS.Sidewalk, Material = Enum.Material.Concrete }, main)
	part({ Name = "Road", Size = Vector3.new(18, 0.05, 130), CFrame = CFrame.new(P(4, -80, 0.22)), Color = COLORS.Asphalt, Material = Enum.Material.Asphalt }, main)

	-- First three pads: 35 to 70 studs, Radius 8; Bakery straight ahead of Slingshot 2.
	pad("Bakery", 1, -8, -38, main, { Radius = 8 })
	pad("Post Office", 1, 10, -56, main, { Radius = 8 })
	-- Zone review 2026-12-21: Toy Store moved off its shop wall; Library and Diner
	-- pulled in from 112-121 studs (needed 98-100% power) to about 100-105, and the
	-- Diner pad no longer overlaps the Town Hall building.
	pad("Toy Store", 1, 22, -42, main, { Radius = 8 })
	pad("Town Hall", 1, 2, -92, main)
	pad("Library", 1, -20, -98, main)
	pad("Diner", 1, 20, -100, main)

	shop("Bakery", -26, -36, 16, 14, Color3.fromRGB(240, 200, 150), main, 90)
	shop("Post Office", 30, -62, 18, 16, Color3.fromRGB(110, 140, 220), main, -90)
	shop("Toy Store", 38, -30, 14, 13, Color3.fromRGB(240, 120, 180), main, -90)
	shop("Town Hall", 2, -124, 30, 24, Color3.fromRGB(220, 220, 210), main)
	shop("Library", -38, -110, 18, 16, Color3.fromRGB(170, 110, 80), main, 90)
	shop("Diner", 22, -138, 16, 12, Color3.fromRGB(230, 90, 90), main)

	-- Zone review: bales kept off pad lips (Bakery pair moved back, the bale inside
	-- the Toy Store pad removed, the Diner-side bale moved to make room).
	for _, b in { { -16, -26, 0 }, { 0, -26, 0 }, { -14, -60, 90 }, { 34, -46, 0 }, { -10, -94, 0 }, { 6, -104, 0 }, { -30, -96, 90 }, { 8, -112, 90 } } do
		hayBale(b[1], b[2], main, b[3])
	end
	for _, l in { { -12, -20 }, { 20, -20 }, { -12, -70 }, { 20, -70 }, { -12, -120 }, { 20, -120 } } do
		lamp(l[1], l[2], main)
	end

	-------------------------------------------------------------- Zone 2: Suburbs
	local sub = folder("Suburbs", map)
	part({ Name = "SuburbsGround", Size = Vector3.new(146, 0.2, 172), CFrame = CFrame.new(P(104, -162, 0.1)), Color = COLORS.Grass, Material = Enum.Material.Grass }, sub)
	-- Hedge around the Suburbs with one gate on the Main Street side (west, z -100).
	local hx1, hx2, hz1, hz2 = 31, 177, -76, -248
	fence(hx1, hz1, hx2, hz1, sub, 8, COLORS.Hedge, "Hedge")
	fence(hx2, hz1, hx2, hz2, sub, 8, COLORS.Hedge, "Hedge")
	fence(hx1, hz2, hx2, hz2, sub, 8, COLORS.Hedge, "Hedge")
	fence(hx1, hz1, hx1, -94, sub, 8, COLORS.Hedge, "Hedge")
	fence(hx1, -106, hx1, hz2, sub, 8, COLORS.Hedge, "Hedge")
	for _, h in sub:GetChildren() do
		if h.Name == "Hedge" then
			(h :: Part).Material = Enum.Material.Grass
		end
	end
	local gate = part({
		Name = "SuburbsGate",
		Size = Vector3.new(0.8, 9, 12),
		CFrame = CFrame.new(P(hx1, -100, 4.5)),
		Color = Color3.fromRGB(90, 150, 235),
		Material = Enum.Material.ForceField,
		Transparency = 0.3,
	}, sub)
	gate:SetAttribute("Zone", 2)
	CollectionService:AddTag(gate, Config.Tags.ZoneGate)
	billboard(`SUBURBS  ·  {Config.Zones[2].Stars} ★`, gate, 7, Color3.fromRGB(150, 200, 255), 250)

	-- Maple and Birch: 110 to 150 studs from Slingshot 2, so a Slingshot with a
	-- little Power reaches them before the Cannon is affordable.
	pad("Maple House", 2, 72, -92, sub)
	pad("Birch House", 2, 44, -122, sub)
	-- Zone review: Cannon targets get wider pads (power timing windows were 35-50 ms).
	pad("Oak House", 2, 112, -150, sub, { Radius = 7 })
	pad("Pine House", 2, 62, -200, sub, { Radius = 7 })
	pad("Cedar House", 2, 146, -222, sub, { Radius = 8 })

	house("Maple House", 72, -110, Color3.fromRGB(240, 220, 160), sub)
	house("Birch House", 44, -140, Color3.fromRGB(200, 230, 240), sub)
	house("Oak House", 112, -168, Color3.fromRGB(220, 180, 140), sub)
	house("Pine House", 62, -218, Color3.fromRGB(190, 220, 170), sub)
	house("Cedar House", 146, -240, Color3.fromRGB(230, 190, 210), sub, 0)

	-- Small yards: picket fences (hard) between houses.
	fence(56, -84, 56, -104, sub)
	fence(88, -84, 88, -104, sub)
	fence(96, -132, 128, -132, sub)
	fence(46, -184, 78, -184, sub)
	fence(130, -204, 162, -204, sub)
	-- Backyard pools (soft) and a few hay bales.
	pool(96, -112, sub)
	pool(132, -170, sub)
	pool(84, -214, sub)
	hayBale(60, -128, sub, 90)
	hayBale(126, -148, sub, 0)

	-------------------------------------------------------------- Relay Slingshots
	-- Catchers stand on the catch spot, catch a package launched from the Depot,
	-- then relay it on toward the Suburbs for a combo link.
	local relay = folder("Relay", map)
	local relays = {
		-- Zone review: aimed at the nearer houses. Pine (142 studs) and Cedar (186)
		-- were out of Relay range; Birch is 68 studs and Oak 112 (Relay Range 160).
		{ name = "Relay Slingshot 1", x = -4, z = -74, target = P(44, -122) },
		{ name = "Relay Slingshot 2", x = 22, z = -84, target = P(112, -150) },
	}
	for _, r in relays do
		local pos = P(r.x, r.z, GROUND + 1)
		launcher(r.name, "Relay", facing(pos, r.target), relay)
		local spot = part({
			Name = "CatchSpot",
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(0.3, 8, 8),
			CFrame = (facing(pos, r.target) * CFrame.new(0, -0.85, 7)) * CFrame.Angles(0, 0, math.rad(90)),
			Color = Color3.fromRGB(120, 190, 255),
			Material = Enum.Material.Neon,
			Transparency = 0.4,
			CanCollide = false,
		}, relay)
		billboard("CATCH SPOT", spot, 4, Color3.fromRGB(150, 210, 255), 150)
	end
end

return MapBuilder
