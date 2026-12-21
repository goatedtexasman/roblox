--[[
	DataService
	Loads and saves each player's company with DataStoreService. Other services
	change data only through DataService.Update, which fires DataService.Changed
	so attributes and leaderstats stay in sync.

	Every player owns a company profile. When they play as a guest in someone
	else's crew, the HOST's profile is the shared wallet/upgrades (see
	CrewService); the guest's own profile still collects their Stars and their
	25% Paycheck.

	Personal player attributes (read-only for clients):
	  Cash, Stars, Deliveries, DataLoaded
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local DataService = {}

export type Profile = {
	Cash: number,
	Stars: number,
	Deliveries: number,
	Upgrades: { [string]: number },
	Launchers: { [string]: boolean },
	Onboarded: boolean, -- finished OnboardingFlow's first launch
}

local changedEvent = Instance.new("BindableEvent")
DataService.Changed = changedEvent.Event -- (player: Player)

local profiles: { [Player]: Profile } = {}
local store: DataStore? = nil

local function defaultProfile(): Profile
	local upgrades = {}
	for id in Config.Upgrades do
		upgrades[id] = 0
	end
	return {
		Cash = Config.Economy.StartingCash,
		Stars = 0,
		Deliveries = 0,
		Upgrades = upgrades,
		Launchers = { Slingshot = true },
		Onboarded = false,
	}
end

-- Copies saved values over defaults, ignoring unknown keys and wrong types,
-- so adding new fields later never breaks old saves.
local function merge(into: any, from: any)
	for k, v in from do
		local cur = into[k]
		if cur == nil then
			if type(into) == "table" and next(into) ~= nil and type(k) == "string" and type(v) == "boolean" then
				into[k] = v -- new launcher keys
			end
		elseif type(cur) == "table" and type(v) == "table" then
			merge(cur, v)
		elseif type(cur) == type(v) then
			into[k] = v
		end
	end
end

local function key(player: Player): string
	return "u_" .. player.UserId
end

local function mirror(player: Player)
	local p = profiles[player]
	if not p then
		return
	end
	player:SetAttribute("Cash", p.Cash)
	player:SetAttribute("Stars", p.Stars)
	player:SetAttribute("Deliveries", p.Deliveries)
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		(ls:FindFirstChild("Cash") :: IntValue).Value = p.Cash;
		(ls:FindFirstChild("Stars") :: IntValue).Value = p.Stars
	end
end

local function load(player: Player): Profile
	local profile = defaultProfile()
	if not store then
		return profile
	end
	for attempt = 1, 3 do
		local ok, result = pcall(function()
			return (store :: DataStore):GetAsync(key(player))
		end)
		if ok then
			if type(result) == "table" then
				merge(profile, result)
			end
			return profile
		end
		warn(`[DataService] load failed for {player.Name} (attempt {attempt}): {result}`)
		task.wait(attempt)
	end
	-- Could not load: let them play, but never overwrite their real save.
	player:SetAttribute("DataSaveDisabled", true)
	return profile
end

local function save(player: Player)
	local profile = profiles[player]
	if not (store and profile) or player:GetAttribute("DataSaveDisabled") then
		return
	end
	local ok, err = pcall(function()
		(store :: DataStore):UpdateAsync(key(player), function()
			return profile
		end)
	end)
	if not ok then
		warn(`[DataService] save failed for {player.Name}: {err}`)
	end
end

local function onPlayerAdded(player: Player)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	for _, name in { "Cash", "Stars" } do
		local v = Instance.new("IntValue")
		v.Name = name
		v.Parent = ls
	end
	ls.Parent = player

	local profile = load(player)
	if not player.Parent then
		return
	end
	profiles[player] = profile
	mirror(player)
	player:SetAttribute("DataLoaded", true)
	changedEvent:Fire(player)
end

function DataService.Get(player: Player): Profile?
	return profiles[player]
end

-- Yields until the profile is loaded (or the player leaves).
function DataService.WaitFor(player: Player): Profile?
	while player.Parent and not profiles[player] do
		task.wait(0.1)
	end
	return profiles[player]
end

-- fn mutates the profile. Returns false if the player has no profile.
function DataService.Update(player: Player, fn: (Profile) -> ()): boolean
	local p = profiles[player]
	if not p then
		return false
	end
	fn(p)
	mirror(player)
	changedEvent:Fire(player)
	return true
end

function DataService.Init()
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(Config.Data.StoreName)
	end)
	if ok then
		store = result
	else
		warn("[DataService] DataStores unavailable (turn on Studio API access to test saving):", result)
	end

	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, p in Players:GetPlayers() do
		task.spawn(onPlayerAdded, p)
	end
	Players.PlayerRemoving:Connect(function(player)
		save(player)
		profiles[player] = nil
	end)

	game:BindToClose(function()
		for _, player in Players:GetPlayers() do
			task.spawn(save, player)
		end
		task.wait(2)
	end)

	task.spawn(function()
		while true do
			task.wait(Config.Data.AutosaveInterval)
			for _, player in Players:GetPlayers() do
				task.spawn(save, player)
			end
		end
	end)
end

return DataService
