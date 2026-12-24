-- Items, hauls and pay. The server decides what is stuck to whom; each client flies its own helicopter.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Items = require(ReplicatedStorage.Shared.Items)
local Haul = require(ReplicatedStorage.Shared.Haul)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

Players.CharacterAutoLoads = false -- you are the helicopter

local map = workspace:FindFirstChild("Map")
if not map then
	map = require(script.Parent.World.MapBuilder).Build()
	map.Parent = workspace
end
local loose = Instance.new("Folder")
loose.Name = "Items"
loose.Parent = map

-- Where things stand in town. Small things are nearest the yards.
local SPOTS = {
	Cone = { { -180, 145 }, { -120, 138 }, { -55, 150 }, { -25, 135 }, { 30, 148 }, { 70, 132 }, { 125, 145 }, { 185, 138 } },
	Bin = { { -150, 120 }, { -90, 140 }, { 0, 125 }, { 95, 150 }, { 150, 122 } },
	Mailbox = { { -210, 115 }, { -20, 95 }, { 105, 115 }, { 210, 110 } },
	Bench = { { -120, 60 }, { -10, 55 }, { 100, 50 }, { 180, 40 } },
	Cow = { { -200, 30 }, { -55, 30 }, { 60, 35 }, { 205, 0 } },
	Car = { { -160, -45 }, { -60, -50 }, { 45, -55 }, { 155, -50 }, { 60, -10 } },
	Truck = { { -110, -160 }, { 30, -170 }, { 150, -170 } },
	Shed = { { -190, -200 }, { 90, -210 } },
}

local function spawnItem(id, x, z, ownerId)
	local item = Items[id]
	local part = Instance.new("Part")
	part.Name = item.name
	part.Anchored = true
	part.CanCollide = false
	part.Size = Vector3.new(item.x, item.y, item.z)
	part.Position = Vector3.new(x, item.y / 2, z)
	part.Color = Color3.fromRGB(table.unpack(item.color))
	part.Material = Enum.Material.SmoothPlastic
	part:SetAttribute("Item", id)
	if ownerId then
		part:SetAttribute("Owner", ownerId)
		part:SetAttribute("OwnerUntil", workspace:GetServerTimeNow() + Config.OwnerSeconds)
	end
	part.Parent = loose
	return part
end

local function spot(id, at)
	local part = spawnItem(id, at[1], at[2])
	part.AncestryChanged:Connect(function()
		if not part.Parent then
			task.delay(Config.Respawn, spot, id, at)
		end
	end)
end
for id, list in SPOTS do
	for _, at in list do
		spot(id, at)
	end
end

local players = {} -- [Player] = { yard, haul, heli, magnet, reported, crashed }

local function send(player)
	Remotes.State:FireAllClients(player.UserId, players[player].haul, players[player].yard)
end

local function flat(a, b)
	return Vector2.new(a.X - b.X, a.Z - b.Z).Magnitude
end

local function join(player)
	local taken = {}
	for _, data in players do
		taken[data.yard] = true
	end
	local yard = 1
	while taken[yard] and yard < #Config.Yards do
		yard += 1
	end
	local start = Vector3.new(Config.Yards[yard], Config.Cruise, Config.YardZ)
	players[player] = { yard = yard, haul = {}, heli = start, magnet = start - Vector3.yAxis * Config.RopeShort, reported = os.clock(), crashed = 0 }

	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	local cash = Instance.new("IntValue")
	cash.Name = "Cash"
	cash.Parent = stats
	stats.Parent = player
	send(player)
end

-- Moves a point out of any building, where nothing could ever pick it up again
local function outside(x, z, item)
	local margin = math.max(item.x, item.z) / 2 + 2
	for _, building in map.Buildings:GetChildren() do
		local at = building.Position
		local dx, dz = x - at.X, z - at.Z
		local halfX, halfZ = building.Size.X / 2 + margin, building.Size.Z / 2 + margin
		if math.abs(dx) < halfX and math.abs(dz) < halfZ then
			-- Out through the nearest wall
			if halfX - math.abs(dx) < halfZ - math.abs(dz) then
				x = at.X + (dx < 0 and -halfX or halfX)
			else
				z = at.Z + (dz < 0 and -halfZ or halfZ)
			end
		end
	end
	return x, z
end

-- Throws pieces onto the ground around a point. They stay the player's for a while.
local function scatter(player, pieces, around)
	for i, id in pieces do
		local x, _, z = Haul.direction(i)
		local far = 6 + i % 3 * 4
		local limit = Config.HalfSize
		local px, pz = outside(math.clamp(around.X + x * far, -limit, limit), math.clamp(around.Z + z * far, -limit, limit), Items[id])
		local part = spawnItem(id, px, pz, player.UserId)
		task.delay(Config.LooseSeconds, part.Destroy, part)
	end
end

local function finite(v)
	return typeof(v) == "Vector3" and v.X == v.X and v.Y == v.Y and v.Z == v.Z and v.Magnitude < 2000
end

Remotes.Report.OnServerEvent:Connect(function(player, heli, magnet)
	local data = players[player]
	if not data or not finite(heli) or not finite(magnet) then
		return
	end
	local now = os.clock()
	-- Ignore jumps no helicopter could make
	if flat(heli, data.heli) > Config.TopSpeed * 1.5 * (now - data.reported) + 15 or flat(magnet, heli) > Config.RopeLong then
		return
	end
	data.heli, data.magnet, data.reported = heli, magnet, now
	for other in players do
		if other ~= player then
			Remotes.Others:FireClient(other, player.UserId, heli, magnet)
		end
	end
end)

Remotes.Grab.OnServerEvent:Connect(function(player, part)
	local data = players[player]
	if not data or typeof(part) ~= "Instance" or part.Parent ~= loose then
		return
	end
	local id = part:GetAttribute("Item")
	local owner = part:GetAttribute("Owner")
	if owner and owner ~= player.UserId and workspace:GetServerTimeNow() < part:GetAttribute("OwnerUntil") then
		return
	end
	local reach = Haul.radius(Items, data.haul) + math.max(part.Size.X, part.Size.Z) / 2 + 12
	if #data.haul < Items[id].need or (part.Position - data.magnet).Magnitude > reach then
		return
	end
	table.insert(data.haul, id)
	part:Destroy()
	send(player)
end)

Remotes.Release.OnServerEvent:Connect(function(player)
	local data = players[player]
	if not data or #data.haul == 0 then
		return
	end
	local haul = data.haul
	data.haul = {}
	local home = Vector3.new(Config.Yards[data.yard], 0, Config.YardZ)
	if flat(data.magnet, home) <= Config.YardRadius then
		local pay = Haul.value(Items, haul, Config.BonusPerItem)
		player.leaderstats.Cash.Value += pay
		Remotes.Note:FireClient(player, `+${pay}  ({#haul} {#haul == 1 and "thing" or "things"})`)
	else
		scatter(player, haul, data.magnet)
		Remotes.Note:FireClient(player, "Dropped! Drop it in your yard to get paid")
	end
	send(player)
end)

Remotes.Crash.OnServerEvent:Connect(function(player)
	local data = players[player]
	if not data or #data.haul == 0 or os.clock() - data.crashed < 1 then
		return
	end
	data.crashed = os.clock()
	local lost = {}
	for _ = 1, math.ceil(#data.haul * Config.CrashLoses) do
		table.insert(lost, table.remove(data.haul))
	end
	scatter(player, lost, data.magnet)
	Remotes.Note:FireClient(player, `CRASH! Lost {#lost}`)
	send(player)
end)

-- A client asks once it is listening, so nothing sent while it loaded is lost
Remotes.Ready.OnServerEvent:Connect(function(player)
	for other, data in players do
		Remotes.State:FireClient(player, other.UserId, data.haul, data.yard)
	end
end)

Players.PlayerAdded:Connect(join)
for _, player in Players:GetPlayers() do
	join(player)
end
Players.PlayerRemoving:Connect(function(player)
	players[player] = nil
	Remotes.State:FireAllClients(player.UserId, {}, nil)
end)
