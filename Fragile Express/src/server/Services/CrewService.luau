--[[
	CrewService
	Shared crew company (decided by gtxm, 2026-12-08): the HOST's company owns
	the Cash wallet, upgrades and launchers, saved on the host's data. Guests
	earn their own Stars and a 25% Paycheck into their own company.

	Every player starts as host of a crew of one. JoinCrew(hostUserId) makes them
	a guest in that crew; JoinCrew(nil) or JoinCrew(own id) goes back to solo.
	A crew shares one active order (OrderService).

	Attributes mirrored on every crew member (read-only for clients):
	  CrewHostUserId: number          host of the crew this player is in
	  CrewSize: number
	  CompanyCash: number             the host's wallet (what upgrades spend)
	  Upgrade_Power / Upgrade_AimAssist / Upgrade_BubbleWrap / Upgrade_Reload
	  OwnsLauncher_Slingshot / _Cannon / _MegaCannon: boolean
	  ZoneUnlocked: number            highest zone the crew can take orders for

	Not built yet (design doc, CrewService): Catch Net, Spotter Flag, roles.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local DataService = require(script.Parent.DataService)

local CrewService = {}

CrewService.PaycheckShare = 0.25

-- host -> ordered list of members (host first)
local crews: { [Player]: { Player } } = {}
local hostOf: { [Player]: Player } = {}

local crewChanged = Instance.new("BindableEvent")
CrewService.CrewChanged = crewChanged.Event -- (host: Player)

function CrewService.GetHost(player: Player): Player
	return hostOf[player] or player
end

function CrewService.GetMembers(host: Player): { Player }
	return crews[host] or { host }
end

function CrewService.IsHost(player: Player): boolean
	return CrewService.GetHost(player) == player
end

-- The company profile this player is spending/upgrading with right now.
function CrewService.GetCompany(player: Player): DataService.Profile?
	return DataService.Get(CrewService.GetHost(player))
end

function CrewService.GetUpgradeLevel(player: Player, upgradeId: string): number
	local company = CrewService.GetCompany(player)
	return if company then company.Upgrades[upgradeId] or 0 else 0
end

function CrewService.OwnsLauncher(player: Player, tier: string): boolean
	local def = Config.LauncherTiers[tier]
	if def and def.AlwaysOwned then
		return true
	end
	local company = CrewService.GetCompany(player)
	return company ~= nil and company.Launchers[tier] == true
end

-- Highest zone the host has opened: enough Stars, the launcher the zone needs
-- (Harbor: Cannon), and only zones that exist in this build (Config.MvpMaxZone).
-- Zones open in order, so a missing requirement stops the walk.
function CrewService.GetZoneUnlocked(player: Player): number
	local company = CrewService.GetCompany(player)
	local stars = if company then company.Stars else 0
	local best = 1
	for i = 2, Config.MvpMaxZone or #Config.Zones do
		local zone = Config.Zones[i]
		if not zone or stars < zone.Stars then
			break
		end
		if zone.NeedsLauncher and not (company and company.Launchers[zone.NeedsLauncher]) then
			break
		end
		best = i
	end
	return best
end

local function mirrorCrew(host: Player)
	local members = CrewService.GetMembers(host)
	local company = DataService.Get(host)
	local zone = CrewService.GetZoneUnlocked(host)
	for _, m in members do
		m:SetAttribute("CrewHostUserId", host.UserId)
		m:SetAttribute("CrewSize", #members)
		m:SetAttribute("ZoneUnlocked", zone)
		if company then
			m:SetAttribute("CompanyCash", company.Cash)
			m:SetAttribute("CompanyStars", company.Stars)
			for id in Config.Upgrades do
				m:SetAttribute("Upgrade_" .. id, company.Upgrades[id] or 0)
			end
			for tier, def in Config.LauncherTiers do
				m:SetAttribute("OwnsLauncher_" .. tier, def.AlwaysOwned == true or company.Launchers[tier] == true)
			end
		end
	end
end

local function removeFromCrew(player: Player)
	local host = hostOf[player]
	if not host then
		return
	end
	hostOf[player] = nil
	local list = crews[host]
	if list then
		local i = table.find(list, player)
		if i then
			table.remove(list, i)
		end
	end
	mirrorCrew(host)
	crewChanged:Fire(host)
end

-- Host leaves or disbands: everyone goes back to their own company.
local function disband(host: Player)
	local list = crews[host]
	if not list then
		return
	end
	for _, m in list do
		if m ~= host then
			hostOf[m] = nil
			crews[m] = { m }
			mirrorCrew(m)
			crewChanged:Fire(m)
			if m.Parent then
				Remotes.Get("Notify"):FireClient(m, "Your crew host left. You're running your own company again.", "info")
			end
		end
	end
	crews[host] = { host }
end

function CrewService.Join(player: Player, host: Player?)
	if host == nil or host == player then
		removeFromCrew(player)
		crews[player] = { player }
		mirrorCrew(player)
		crewChanged:Fire(player)
		return
	end
	host = CrewService.GetHost(host) -- joining a guest joins their host
	if host == player or CrewService.GetHost(player) == host then
		return
	end
	local list = crews[host]
	if not list or #list >= Config.Orders.MaxCrew then
		Remotes.Get("Notify"):FireClient(player, "That crew is full.", "bad")
		return
	end
	-- Leaving your own crew sends your guests home.
	disband(player)
	removeFromCrew(player)
	crews[player] = nil
	hostOf[player] = host
	table.insert(list, player)
	mirrorCrew(host)
	crewChanged:Fire(host)
	crewChanged:Fire(player)
	Remotes.Get("Notify"):FireClient(host, `{player.DisplayName} joined your crew!`, "good")
	Remotes.Get("Notify"):FireClient(player, `You joined {host.DisplayName}'s crew.`, "good")
end

function CrewService.Init()
	local function onAdded(player: Player)
		crews[player] = crews[player] or { player }
		DataService.WaitFor(player)
		if player.Parent then
			mirrorCrew(CrewService.GetHost(player))
		end
	end
	Players.PlayerAdded:Connect(onAdded)
	for _, p in Players:GetPlayers() do
		task.spawn(onAdded, p)
	end
	Players.PlayerRemoving:Connect(function(player)
		disband(player)
		removeFromCrew(player)
		crews[player] = nil
	end)

	-- Re-mirror a crew whenever its host's company data changes.
	DataService.Changed:Connect(function(player)
		if crews[player] then
			mirrorCrew(player)
		end
	end)

	Remotes.Get("JoinCrew").OnServerEvent:Connect(function(player, hostUserId)
		if hostUserId ~= nil and type(hostUserId) ~= "number" then
			return
		end
		local host = if hostUserId then Players:GetPlayerByUserId(hostUserId) else nil
		CrewService.Join(player, host)
	end)
end

return CrewService
