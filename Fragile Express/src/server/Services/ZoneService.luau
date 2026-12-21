--[[
	ZoneService
	Zone unlocks by Stars (the crew host's), zone progress for the UI, and the
	unlock moment.

	Rules (design doc): Zone 2 Suburbs opens at 30 Stars. Zones open in order;
	a zone that needs a launcher (Harbor: Cannon) also needs the company to own
	it. Only zones up to Config.MvpMaxZone exist in this build.

	Player attributes mirrored on every crew member (read-only for clients):
	  ZoneUnlocked     number   highest open zone (set by CrewService)
	  CompanyStars     number   the host's Stars (set by CrewService)
	  NextZone         number   next zone to open, 0 when none left in this build
	  NextZoneName     string
	  NextZoneStars    number   Stars it needs
	  NextZoneNeeds    string   launcher it also needs, "" if none

	Remote ZoneUnlocked (S->C) { Zone, Name, PayMultiplier } to every crew
	member when the host crosses a threshold. ZoneService.Changed fires
	(host, zone) for OrderService to re-roll offers.

	Zone gates: parts tagged "ZoneGate" with attribute Zone block the walk into
	a locked zone. The client (ZoneGates.client) opens them locally.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CrewService = require(script.Parent.CrewService)

local ZoneService = {}

local changed = Instance.new("BindableEvent")
ZoneService.Changed = changed.Event -- (host: Player, zone: number)

local lastZone: { [Player]: number } = {}

function ZoneService.GetUnlocked(player: Player): number
	return CrewService.GetZoneUnlocked(player)
end

local function mirrorProgress(host: Player)
	local unlocked = CrewService.GetZoneUnlocked(host)
	local nextZone = unlocked + 1
	local def = Config.Zones[nextZone]
	local exists = def ~= nil and nextZone <= (Config.MvpMaxZone or #Config.Zones)
	for _, m in CrewService.GetMembers(host) do
		m:SetAttribute("NextZone", if exists then nextZone else 0)
		m:SetAttribute("NextZoneName", if exists then def.Name else "")
		m:SetAttribute("NextZoneStars", if exists then def.Stars else 0)
		m:SetAttribute("NextZoneNeeds", if exists and def.NeedsLauncher then def.NeedsLauncher else "")
	end
end

local function check(host: Player)
	if not CrewService.IsHost(host) then
		return
	end
	mirrorProgress(host)
	local now = CrewService.GetZoneUnlocked(host)
	local before = lastZone[host]
	lastZone[host] = now
	if before == nil or now <= before then
		return -- first load, or nothing new
	end
	for zone = before + 1, now do
		local def = Config.Zones[zone]
		for _, m in CrewService.GetMembers(host) do
			Remotes.Get("ZoneUnlocked"):FireClient(m, { Zone = zone, Name = def.Name, PayMultiplier = def.PayMultiplier })
		end
	end
	changed:Fire(host, now)
end

function ZoneService.Init()
	DataService.Changed:Connect(function(player)
		-- Data changes on a guest (their own Stars) don't change the crew's zones,
		-- but a host's do.
		check(player)
	end)
	CrewService.CrewChanged:Connect(function(host)
		local h = CrewService.GetHost(host)
		lastZone[h] = CrewService.GetZoneUnlocked(h)
		mirrorProgress(h)
	end)
	Players.PlayerRemoving:Connect(function(p)
		lastZone[p] = nil
	end)
	for _, p in Players:GetPlayers() do
		task.spawn(check, p)
	end
end

return ZoneService
