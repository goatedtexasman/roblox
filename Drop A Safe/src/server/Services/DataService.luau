--[[
	Player data: load, save and the only place values change.
	Mirrors Cash, Rebirths, Strength, Lift and Slots to player attributes for the client.
	If a load fails the player can still play, but nothing is saved over their real data.
]]
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)

local DataService = {}
local profiles = {} -- [player] = { Data, CanSave }
local store

local MIRRORED = { "Cash", "Rebirths", "Strength", "Lift", "Slots" }

local function newData()
	return {
		Cash = 0, Rebirths = 0,
		Strength = Upgrades.Strength.Start, Lift = Upgrades.Lift.Start, Slots = Upgrades.Slots.Start,
		Loot = {}, -- [slot number as string] = loot id
		LastSeen = 0,
	}
end

local function mirror(player, key)
	player:SetAttribute(key, profiles[player].Data[key])
	local stats = player:FindFirstChild("leaderstats")
	local value = stats and stats:FindFirstChild(key)
	if value then
		value.Value = math.floor(profiles[player].Data[key])
	end
end

function DataService.Get(player)
	local profile = profiles[player]
	return profile and profile.Data
end

function DataService.Set(player, key, value)
	local data = DataService.Get(player)
	if data then
		data[key] = value
		mirror(player, key)
	end
end

function DataService.AddCash(player, amount)
	local data = DataService.Get(player)
	if data then
		DataService.Set(player, "Cash", data.Cash + amount)
	end
end

function DataService.Spend(player, amount)
	local data = DataService.Get(player)
	if not data or data.Cash < amount then
		return false
	end
	DataService.Set(player, "Cash", data.Cash - amount)
	return true
end

local function save(player)
	local profile = profiles[player]
	if not (profile and profile.CanSave and store) then
		return
	end
	profile.Data.LastSeen = os.time()
	local ok, err = pcall(function()
		store:UpdateAsync("p_" .. player.UserId, function()
			return profile.Data
		end)
	end)
	if not ok then
		warn("[DataService] Save failed for", player.Name, err)
	end
end

function DataService.Init()
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(Game.DataStoreName)
	end)
	if ok then
		store = result
	else
		warn("[DataService] Saving is off (publish the place and enable Studio API access):", result)
	end
end

function DataService.PlayerAdded(player)
	local data = newData()
	local canSave = false
	if store then
		local ok, saved = pcall(function()
			return store:GetAsync("p_" .. player.UserId)
		end)
		canSave = ok
		if ok and saved then
			for key, value in saved do
				data[key] = value
			end
		elseif not ok then
			warn("[DataService] Load failed, this session will not save:", saved)
		end
	end
	if not player.Parent then
		return
	end
	profiles[player] = { Data = data, CanSave = canSave }

	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	for _, key in { "Cash", "Rebirths" } do
		local value = Instance.new("NumberValue")
		value.Name = key
		value.Parent = stats
	end
	stats.Parent = player
	for _, key in MIRRORED do
		mirror(player, key)
	end
end

function DataService.PlayerRemoving(player)
	save(player)
	profiles[player] = nil
end

function DataService.Start()
	game:BindToClose(function()
		local pending = 0
		for _, player in Players:GetPlayers() do
			pending += 1
			task.spawn(function()
				save(player)
				pending -= 1
			end)
		end
		while pending > 0 do
			task.wait()
		end
	end)
	while true do
		task.wait(Game.AutosaveSeconds)
		for player in profiles do
			task.spawn(save, player)
		end
	end
end

return DataService
