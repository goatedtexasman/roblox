--!nonstrict
-- Company: the shared crew company the local player works for.
-- Design decision (gtxm): upgrades belong to a shared crew company. The HUD shows the
-- company wallet (the host's Cash) and the player's own Stars.
--
-- Player attributes set by the gameplay server (CrewService / DataService):
--   CrewHostUserId   number   host of my crew (my own UserId when solo)
--   CrewSize         number
--   CompanyCash      number   the host's Cash = company wallet
--   Upgrade_<id>     number   company upgrade levels (Power, AimAssist, BubbleWrap, Reload)
--   OwnsLauncher_<tier> bool  Slingshot, Cannon, MegaCannon
--   ZoneUnlocked     number
--   HasDoubleCash    bool
-- leaderstats.Cash is always the player's OWN company's Cash; leaderstats.Stars their own Stars.

local Players = game:GetService("Players")

local Util = require(script.Parent.Util)

local Company = {}

local player = Players.LocalPlayer

function Company.hostUserId(): number
	local h = player:GetAttribute("CrewHostUserId")
	return if typeof(h) == "number" and h ~= 0 then h else player.UserId
end

function Company.isHost(): boolean
	return Company.hostUserId() == player.UserId
end

function Company.getCash(): number
	local c = player:GetAttribute("CompanyCash")
	if typeof(c) == "number" then
		return c
	end
	return Util.getStat("Cash")
end

-- Cash of the player's own company (differs from getCash() while a guest in someone's crew).
function Company.getOwnCash(): number
	return Util.getStat("Cash")
end

function Company.getName(): string
	local host = Players:GetPlayerByUserId(Company.hostUserId())
	local name = if host then host.DisplayName else player.DisplayName
	return name .. "'s Express"
end

function Company.crewSize(): number
	local s = player:GetAttribute("CrewSize")
	return if typeof(s) == "number" then s else 1
end

function Company.getUpgradeLevel(id: string): number
	local v = player:GetAttribute("Upgrade_" .. id)
	return if typeof(v) == "number" then v else 0
end

function Company.ownsLauncher(tier: string): boolean
	if tier == "Slingshot" then
		return true
	end
	return player:GetAttribute("OwnsLauncher_" .. tier) == true
end

function Company.zoneUnlocked(): number
	local z = player:GetAttribute("ZoneUnlocked")
	return if typeof(z) == "number" then z else 1
end

-- fn() runs whenever the wallet display could change.
function Company.onCashChanged(fn: () -> ())
	player:GetAttributeChangedSignal("CompanyCash"):Connect(fn)
	player:GetAttributeChangedSignal("CrewHostUserId"):Connect(fn)
	task.spawn(function()
		local cash = Util.waitForStat("Cash")
		cash.Changed:Connect(fn)
		fn()
	end)
end

-- fn() runs whenever levels, ownership, host status or zone change.
function Company.onCompanyChanged(fn: () -> ())
	player.AttributeChanged:Connect(function(attr)
		if attr:sub(1, 8) == "Upgrade_" or attr:sub(1, 13) == "OwnsLauncher_" or attr == "CompanyCash" or attr == "CrewHostUserId" or attr == "ZoneUnlocked" then
			fn()
		end
	end)
end

return Company
