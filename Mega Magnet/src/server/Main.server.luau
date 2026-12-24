-- Items, hauls and pay. The server decides what is stuck to whom; each client flies its own helicopter.
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Items = require(ReplicatedStorage.Shared.Items)
local Haul = require(ReplicatedStorage.Shared.Haul)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Upgrades = require(ReplicatedStorage.Shared.Upgrades)
local Stats = require(ReplicatedStorage.Shared.Stats)
local Looks = require(ReplicatedStorage.Shared.Looks)
local Helis = require(ReplicatedStorage.Shared.Helis)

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
	House = { { -100, -232 }, { 160, -232 } },
	Ship = { { 20, -238 } },
	Statue = { { 232, -215 } },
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
	if item.level > 0 then
		local sign = Instance.new("BillboardGui")
		sign.Size = UDim2.fromOffset(130, 26)
		sign.StudsOffsetWorldSpace = Vector3.new(0, item.y / 2 + 5, 0)
		sign.AlwaysOnTop = true
		sign.MaxDistance = 320
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.Font = Enum.Font.GothamBlack
		label.TextScaled = true
		label.TextColor3 = Color3.new(1, 1, 1)
		label.TextStrokeTransparency = 0
		label.Text = `{item.name}: Magnet {item.level}`
		label.Parent = sign
		sign.Parent = part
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

local players = {} -- [Player] = { yard, haul, heli, magnet, reported, crashed, levels, save }

-- Saving works once the place is published with API access on. Without it, progress lasts the visit.
local hasStore, store = pcall(DataStoreService.GetDataStore, DataStoreService, "MegaMagnet1")
if not hasStore then
	warn("[Save] off:", store)
end

local function save(player)
	local data = players[player]
	-- Never write over a save that could not be read
	if not data or not data.save then
		return
	end
	local ok, err = pcall(store.SetAsync, store, tostring(player.UserId), { cash = player.leaderstats.Cash.Value, levels = data.levels, paint = data.paint, owned = data.owned, met = data.met })
	if not ok then
		warn("[Save] failed:", err)
	end
end

local function state(data)
	return data.haul, data.yard, data.walking, { paint = data.paint, magnet = data.levels.strength or 0, heli = data.levels.heli or 0 }
end

local function send(player)
	Remotes.State:FireAllClients(player.UserId, state(players[player]))
end

local function profile(player)
	local data = players[player]
	Remotes.Profile:FireClient(player, { levels = data.levels, paint = data.paint, owned = data.owned, met = data.met })
end

-- Puts a character on the airfield
local function walk(player, x, z)
	local data = players[player]
	data.walking = true
	send(player)
	player:LoadCharacter()
	local character = player.Character
	if not character or not data.walking then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	humanoid.WalkSpeed = Config.WalkSpeed
	humanoid.Died:Connect(function()
		task.delay(3, function()
			if players[player] == data and data.walking and player.Character == character then
				walk(player, Config.Yards[data.yard], Config.YardZ + 30)
			end
		end)
	end)
	-- Facing the hangars, so whoever you came to see is in front of you
	character:PivotTo(CFrame.lookAt(Vector3.new(x, 5, z), Vector3.new(x, 5, z + 1)))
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
	players[player] = { yard = yard, haul = {}, heli = start, magnet = start - Vector3.yAxis * Config.RopeShort, reported = os.clock(), crashed = 0, levels = {}, save = false, walking = true, paint = "rust", owned = { rust = true }, met = false }
	local data = players[player]

	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	local cash = Instance.new("IntValue")
	cash.Name = "Cash"
	cash.Parent = stats
	local ok, saved = false, nil
	if hasStore then
		ok, saved = pcall(store.GetAsync, store, tostring(player.UserId))
	end
	if not player.Parent then
		return
	end
	if ok then
		data.save = true
		if saved then
			cash.Value = saved.cash or 0
			data.levels = saved.levels or {}
			data.paint = saved.paint or data.paint
			data.owned = saved.owned or data.owned
			data.met = saved.met or false
		end
	end
	-- Cash appears only once loading is over, so nothing earned early is overwritten
	stats.Parent = player
	profile(player)
	-- New workers start next to their uncle
	if data.met then
		walk(player, Config.Yards[data.yard], Config.YardZ + 30)
	else
		walk(player, Config.People.uncle[1], Config.People.uncle[2] - 9)
	end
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
	if not data or data.walking or not finite(heli) or not finite(magnet) then
		return
	end
	local now = os.clock()
	-- Ignore jumps no helicopter could make
	if flat(heli, data.heli) > Stats.config(Config, data.levels, Helis).TopSpeed * 1.5 * (now - data.reported) + 15 or flat(magnet, heli) > Config.RopeLong then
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
	if not data or data.walking or typeof(part) ~= "Instance" or part.Parent ~= loose then
		return
	end
	local id = part:GetAttribute("Item")
	local owner = part:GetAttribute("Owner")
	if owner and owner ~= player.UserId and workspace:GetServerTimeNow() < part:GetAttribute("OwnerUntil") then
		return
	end
	local reach = Haul.radius(Items, data.haul) + math.max(part.Size.X, part.Size.Z) / 2 + 12
	if Stats.blocked(Items[id], #data.haul, data.levels) or (part.Position - data.magnet).Magnitude > reach then
		return
	end
	table.insert(data.haul, id)
	part:Destroy()
	send(player)
end)

Remotes.Release.OnServerEvent:Connect(function(player)
	local data = players[player]
	if not data or #data.haul == 0 or not player:FindFirstChild("leaderstats") then
		return
	end
	local haul = data.haul
	data.haul = {}
	local home = Vector3.new(Config.Yards[data.yard], 0, Config.YardZ)
	if flat(data.magnet, home) <= Config.YardRadius then
		local pay = Stats.pay(Haul.value(Items, haul, Config.BonusPerItem), data.levels)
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
	for _ = 1, math.ceil(#data.haul * Stats.config(Config, data.levels, Helis).CrashLoses) do
		table.insert(lost, table.remove(data.haul))
	end
	scatter(player, lost, data.magnet)
	Remotes.Note:FireClient(player, `CRASH! Lost {#lost}`)
	send(player)
end)

-- True when this player is on foot next to that person
local function talking(player, id)
	local data = players[player]
	local at = Config.People[id]
	local root = player.Character and player.Character.PrimaryPart
	if not data or not data.walking or not at or not root or not player:FindFirstChild("leaderstats") then
		return false
	end
	return flat(root.Position, Vector3.new(at[1], 0, at[2])) <= Config.TalkRange
end

Remotes.Buy.OnServerEvent:Connect(function(player, id)
	for _, upgrade in Upgrades do
		if upgrade.id == id and talking(player, upgrade.vendor) then
			local data = players[player]
			local cash = player.leaderstats.Cash
			local level = data.levels[id] or 0
			local cost = Stats.cost(upgrade, level, data.levels.heli)
			if cost and cash.Value >= cost then
				cash.Value -= cost
				data.levels[id] = level + 1
				profile(player)
				send(player)
			end
		end
	end
end)

Remotes.NewHeli.OnServerEvent:Connect(function(player)
	if not talking(player, "mechanic") then
		return
	end
	local data = players[player]
	local cash = player.leaderstats.Cash
	local tier = data.levels.heli or 0
	local nextHeli = Helis[tier + 2]
	if not nextHeli or cash.Value < nextHeli.price or not Stats.maxed(Upgrades, data.levels) then
		return
	end
	cash.Value -= nextHeli.price
	data.levels.heli = tier + 1
	-- A new machine starts with none of the old one's upgrades
	for _, upgrade in Upgrades do
		if upgrade.vendor == "mechanic" then
			data.levels[upgrade.id] = nil
		end
	end
	profile(player)
	send(player)
	Remotes.Note:FireClient(player, `The {nextHeli.name} is yours!`)
end)

Remotes.Paint.OnServerEvent:Connect(function(player, id)
	for _, paint in Looks.paints do
		if paint.id == id and talking(player, "painter") then
			local data = players[player]
			local cash = player.leaderstats.Cash
			if not data.owned[id] then
				if cash.Value < paint.price then
					return
				end
				cash.Value -= paint.price
				data.owned[id] = true
			end
			data.paint = id
			profile(player)
			send(player)
		end
	end
end)

Remotes.Met.OnServerEvent:Connect(function(player)
	if talking(player, "uncle") then
		players[player].met = true
		profile(player)
	end
end)

Remotes.Land.OnServerEvent:Connect(function(player)
	local data = players[player]
	if not data or data.walking then
		return
	end
	local x = Config.Yards[data.yard]
	if flat(data.magnet, Vector3.new(x, 0, Config.YardZ)) > Config.YardRadius then
		return
	end
	if #data.haul > 0 then
		Remotes.Note:FireClient(player, "Drop your load first")
		return
	end
	walk(player, x, Config.YardZ + 18)
end)

for _, door in map.Yards:GetChildren() do
	local prompt = door:FindFirstChild("Fly")
	if prompt then
		prompt.Triggered:Connect(function(player)
			local data = players[player]
			if not data or not data.walking or data.yard ~= door:GetAttribute("Yard") then
				return
			end
			data.walking = false
			data.heli = Vector3.new(Config.Yards[data.yard], Config.Cruise, Config.YardZ)
			data.magnet = data.heli - Vector3.yAxis * Config.RopeShort
			data.reported = os.clock()
			if player.Character then
				player.Character:Destroy()
				player.Character = nil
			end
			send(player)
		end)
	end
end

-- A client asks once it is listening, so nothing sent while it loaded is lost
Remotes.Ready.OnServerEvent:Connect(function(player)
	for other, data in players do
		Remotes.State:FireClient(player, other.UserId, state(data))
	end
	if players[player] and player:FindFirstChild("leaderstats") then
		profile(player)
	end
end)

Players.PlayerAdded:Connect(join)
for _, player in Players:GetPlayers() do
	task.spawn(join, player)
end
Players.PlayerRemoving:Connect(function(player)
	save(player)
	players[player] = nil
	Remotes.State:FireAllClients(player.UserId, {}, nil)
end)

task.spawn(function()
	while true do
		task.wait(90)
		for player in players do
			save(player)
		end
	end
end)
game:BindToClose(function()
	for player in players do
		save(player)
	end
end)
