--[[
	UpgradeService
	BuyUpgrade(id) buys the next level of an upgrade track (Power, AimAssist,
	BubbleWrap, Reload) or a launcher tier (Cannon, MegaCannon) for the crew's
	company. Only the crew host can spend the company wallet (GUESS: the doc
	does not say whether guests may spend it).

	Costs: Config.UpgradeCost(id, level) = BaseCost x 1.6^level for the next level.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CrewService = require(script.Parent.CrewService)
local EconomyService = require(script.Parent.EconomyService)

local UpgradeService = {}

-- Effect helpers used by other systems. All read the crew company.
function UpgradeService.PowerRangeMultiplier(player: Player): number
	return 1 + CrewService.GetUpgradeLevel(player, "Power") * Config.Upgrades.Power.PerLevel
end

function UpgradeService.PreviewFraction(player: Player): number
	return math.min(1, Config.Launcher.PreviewFraction + CrewService.GetUpgradeLevel(player, "AimAssist") * Config.Upgrades.AimAssist.PerLevel)
end

function UpgradeService.BonusIntegrity(player: Player): number
	return CrewService.GetUpgradeLevel(player, "BubbleWrap") * Config.Upgrades.BubbleWrap.PerLevel
end

function UpgradeService.Cooldown(player: Player): number
	local level = CrewService.GetUpgradeLevel(player, "Reload")
	return Config.Launcher.BaseCooldown * math.max(0.2, 1 - level * Config.Upgrades.Reload.PerLevel)
end

local function notify(player: Player, text: string, kind: string)
	Remotes.Get("Notify"):FireClient(player, text, kind)
end

local function buyUpgrade(player: Player, id: string)
	local company = DataService.Get(player)
	if not company then
		return
	end
	local level = company.Upgrades[id] or 0
	local cost = Config.UpgradeCost(id, level)
	if not cost then
		notify(player, `{Config.Upgrades[id].DisplayName} is maxed out.`, "info")
		return
	end
	if not EconomyService.TrySpend(player, cost) then
		notify(player, `Need ${cost} for {Config.Upgrades[id].DisplayName} {level + 1}.`, "bad")
		return
	end
	DataService.Update(player, function(p)
		p.Upgrades[id] = level + 1
	end)
	notify(player, `{Config.Upgrades[id].DisplayName} upgraded to level {level + 1}!`, "good")
end

local function buyLauncher(player: Player, tier: string)
	local def = Config.LauncherTiers[tier]
	local company = DataService.Get(player)
	if not company then
		return
	end
	if company.Launchers[tier] then
		notify(player, `You already own the {def.DisplayName}.`, "info")
		return
	end
	if CrewService.GetZoneUnlocked(player) < def.RequiresZone then
		notify(player, `The {def.DisplayName} needs Zone {def.RequiresZone} unlocked.`, "bad")
		return
	end
	if not EconomyService.TrySpend(player, def.Cost) then
		notify(player, `Need ${def.Cost} for the {def.DisplayName}.`, "bad")
		return
	end
	DataService.Update(player, function(p)
		p.Launchers[tier] = true
	end)
	notify(player, `Bought the {def.DisplayName}!`, "good")
end

function UpgradeService.Init()
	Remotes.Get("BuyUpgrade").OnServerEvent:Connect(function(player, id)
		if type(id) ~= "string" then
			return
		end
		if not CrewService.IsHost(player) then
			notify(player, "Only your crew host can spend the company wallet.", "bad")
			return
		end
		if Config.Upgrades[id] then
			buyUpgrade(player, id)
		elseif Config.LauncherTiers[id] then
			buyLauncher(player, id)
		end
	end)
end

return UpgradeService
