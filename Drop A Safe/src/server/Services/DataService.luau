--[[
	Player data: load, save and the only place values change.
	Mirrors everything in MIRRORED to player attributes for the client.
	If a load fails the player can still play, but nothing is saved over their real data.

	Session lock: the saved table has Session = { Id, At } while a server is using it. Loading
	waits for the last server to finish saving, and a save only goes through while the lock is
	still ours, so a quick server hop can't lose or copy progress. A crashed server never
	unlocks, so a lock that has not been refreshed for LOCK_SECONDS is ignored.
]]
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)
local Perks = require(Shared.Config.Perks)
local Remotes = require(Shared.Remotes)

local DataService = {}
local profiles = {} -- [player] = { Data, CanSave, Session = lock id }
local gone = setmetatable({}, { __mode = "k" }) -- players who left, maybe while still loading
local busy = 0 -- loads and saves in progress; the server stays open until they finish
local closing = false
local store

local MIRRORED = { "Cash", "Rebirths", "Vault", "CashBoost", "Pan", "PlusDay", "Friends", "Kept_Luck", "PetChoice", "Pet_Hamster", "Pet_Raccoon", "Pet_Bulldog", "Pet_Pig", table.unpack(Upgrades.Order) }
for _, id in Perks.Order do
	table.insert(MIRRORED, id)
end
local LOCK_SECONDS = Game.AutosaveSeconds * 2 + 30 -- every autosave refreshes the lock
local LOCK_WAIT = 30 -- how long a joining player waits for their last server

local function newData()
	local data = {
		Cash = 0, Rebirths = 0,
		BestCash = 0, -- the most ever held at once, for the leaderboard
		Loot = {}, -- [slot number as string] = loot id
		PetChoice = "", -- the pet they want out, a key of Config/Pets
		Pet_Hamster = false, Pet_Raccoon = false, Pet_Bulldog = false, Pet_Pig = false, -- bought? PetService
		Vault = 0, CashBoost = 0, Pan = "", -- VaultService
		PlusDay = 0, -- PlusService
		Kept_Luck = false, -- KeptService, for PassService
		Codes = {}, -- [promo code] = true once used, CodeService
		Referrer = 0, Friends = 0, -- FriendService
		Receipts = {}, -- Robux purchases already given, ProductService
		LastSeen = 0,
	}
	-- Saves from before an upgrade existed get its start level
	for _, id in Upgrades.Order do
		data[id] = Upgrades[id].Start
	end
	for _, id in Perks.Order do
		data[id] = 0
	end
	return data
end

local function keyFor(player)
	return "p_" .. player.UserId
end

local function mirror(player, key)
	player:SetAttribute(key, profiles[player].Data[key])
	local stats = player:FindFirstChild("leaderstats")
	local value = stats and stats:FindFirstChild(key)
	if value then
		value.Value = math.floor(profiles[player].Data[key])
	end
end

-- nil until the player's data has loaded, and after they leave
function DataService.Get(player)
	local profile = profiles[player]
	return profile and profile.Data
end

-- false if this player's save could not be loaded, so what Get returns is not the real thing
function DataService.CanSave(player)
	local profile = profiles[player]
	return profile ~= nil and profile.CanSave
end

-- Studio gets its own stores, so playtests and cheats never touch real saves. "tools/studio.js
-- saved" adds a TestStore name, so tests of saving leave your Studio save alone too.
function DataService.StoreName(name)
	if not RunService:IsStudio() then
		return name
	end
	return name .. "_Studio" .. (game:GetService("ServerStorage"):GetAttribute("TestStore") or "")
end

function DataService.SavingIsOn()
	return store ~= nil
end

function DataService.Set(player, key, value)
	local data = DataService.Get(player)
	if data then
		data[key] = value
		if key == "Cash" then
			data.BestCash = math.max(data.BestCash, value)
		end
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

-- Returns true if it is really saved. final = true also unlocks the data for the next server. Nothing can save after that.
local function save(player, profile, final)
	if not (store and profile.CanSave) then
		return false
	end
	if final then
		profile.CanSave = false
	end
	-- Copied now, before anything yields, so two players saved together always agree on who has what
	profile.Data.LastSeen = os.time()
	local copy = table.clone(profile.Data)
	copy.Loot = table.clone(profile.Data.Loot)
	copy.Receipts = table.clone(profile.Data.Receipts)
	copy.Codes = table.clone(profile.Data.Codes)
	if not final then
		copy.Session = { Id = profile.Session, At = os.time() }
	end

	busy += 1
	local lost = false
	local tries = if final then 4 else 1
	local ok, err
	for try = 1, tries do
		ok, err = pcall(function()
			store:UpdateAsync(keyFor(player), function(old)
				local lock = old and old.Session
				lost = not lock or lock.Id ~= profile.Session
				return if lost then nil else copy
			end)
		end)
		if ok then
			break
		end
		warn("[DataService] Save failed for", player.Name, err)
		if try < tries then
			task.wait(try)
		end
	end
	busy -= 1

	if ok and lost and profile.CanSave then
		-- Another server has this data now, so nothing done here can be kept
		profile.CanSave = false
		player:Kick("Your save was opened in another server.")
	end
	return ok and not lost
end

-- Saves at once and returns true if it worked. For purchases.
function DataService.SaveNow(player)
	local profile = profiles[player]
	return profile ~= nil and save(player, profile, false)
end

-- Gives the lock back without changing anything else
local function unlock(player, session)
	pcall(function()
		store:UpdateAsync(keyFor(player), function(old)
			if old and old.Session and old.Session.Id == session then
				old.Session = nil
				return old
			end
			return nil
		end)
	end)
end

-- Locks and reads the data. Returns "Loaded" and the saved table, or "Locked", "Failed" or "Left".
local function load(player, session)
	local deadline = os.clock() + LOCK_WAIT
	local failures = 0
	local told = false
	while true do
		local locked = false
		local ok, result = pcall(function()
			return (store:UpdateAsync(keyFor(player), function(old)
				local saved = old or {}
				local lock = saved.Session
				locked = lock ~= nil and lock.Id ~= session and os.time() - lock.At < LOCK_SECONDS
				if locked then
					return nil
				end
				saved.Session = { Id = session, At = os.time() }
				return saved
			end))
		end)
		if ok and not locked then
			return "Loaded", result
		end
		if not ok then
			failures += 1
			if failures >= 3 then
				warn("[DataService] Load failed, this session will not save:", result)
				return "Failed"
			end
		elseif os.clock() > deadline then
			return "Locked"
		elseif not told then
			told = true
			Remotes.Toast:FireClient(player, "Waiting for your last server to save")
		end
		task.wait(if ok then 3 else 1)
		if gone[player] or closing then
			return "Left"
		end
	end
end

function DataService.Init()
	-- Set by "tools/studio.js fresh": tests start from zero and leave your Studio save alone
	if RunService:IsStudio() and game:GetService("ServerStorage"):GetAttribute("FreshSave") then
		return
	end
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(DataService.StoreName(Game.DataStoreName))
	end)
	if ok then
		store = result
	else
		warn("[DataService] Saving is off (publish the place and enable Studio API access):", result)
	end
end

-- Returns false if the player should not go on joining
function DataService.PlayerAdded(player)
	local data = newData()
	local session = HttpService:GenerateGUID(false)
	local canSave = false
	if store then
		busy += 1
		local status, saved = load(player, session)
		local left = gone[player] or closing or not player.Parent
		if status == "Failed" or (status == "Loaded" and left) then
			unlock(player, session) -- a failed load may still have locked it
			left = left or gone[player] or not player.Parent
		end
		busy -= 1
		if left then
			return false
		end
		if status == "Locked" then
			player:Kick("Your save is still open in another server. Please try again in a few minutes.")
			return false
		end
		if status == "Loaded" then
			canSave = true
			for key, value in saved do
				if key ~= "Session" then
					data[key] = value
				end
			end
		end
	end
	data.BestCash = math.max(data.BestCash, data.Cash) -- saves from before the leaderboard
	profiles[player] = { Data = data, CanSave = canSave, Session = session }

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
	return true
end

function DataService.PlayerRemoving(player)
	gone[player] = true
	local profile = profiles[player]
	profiles[player] = nil
	if profile then
		task.spawn(save, player, profile, true)
	end
end

function DataService.Start()
	game:BindToClose(function()
		closing = true
		for player, profile in profiles do
			task.spawn(save, player, profile, true)
		end
		-- Also waits for players who left just before the server closed
		while busy > 0 do
			task.wait()
		end
	end)
	while true do
		task.wait(Game.AutosaveSeconds)
		for player, profile in profiles do
			task.spawn(save, player, profile, false)
		end
	end
end

return DataService
