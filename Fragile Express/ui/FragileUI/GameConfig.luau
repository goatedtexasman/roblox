--!nonstrict
-- GameConfig: the gameplay team's shared Config (ReplicatedStorage.Shared.Config), so prices,
-- caps, meter timing and zone names always match the server. When it isn't there (Studio
-- preview with no gameplay scripts), a copy of the design-doc numbers is used instead.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local shared = ReplicatedStorage:WaitForChild("Shared", 3)
local sharedConfig = shared and shared:FindFirstChild("Config")
if sharedConfig then
	local ok, cfg = pcall(require, sharedConfig)
	if ok and type(cfg) == "table" then
		return cfg
	end
	warn("[FragileUI] ReplicatedStorage.Shared.Config failed to load; using built-in numbers.")
end

-- Fallback copy (design doc numbers). Only used for the Studio preview.
local Config = {}
Config.Launcher = { PitchMin = 10, PitchMax = 75, MeterFillTime = 1.5, MinPower = 0.08, BaseCooldown = 4 }
Config.LauncherTiers = {
	Slingshot = { DisplayName = "Slingshot", Range = 120, Cost = 0, RequiresZone = 1, Order = 1 },
	Cannon = { DisplayName = "Cannon", Range = 300, Cost = 1500, RequiresZone = 2, Order = 2 },
	MegaCannon = { DisplayName = "Mega Cannon", Range = 800, Cost = 40000, RequiresZone = 4, Order = 3 },
}
Config.Upgrades = {
	Power = { DisplayName = "Power", BaseCost = 50, MaxLevel = 10, PerLevel = 0.08 },
	AimAssist = { DisplayName = "Aim Assist", BaseCost = 75, MaxLevel = 7, PerLevel = 0.10 },
	BubbleWrap = { DisplayName = "Bubble Wrap", BaseCost = 100, MaxLevel = 10, PerLevel = 6 },
	Reload = { DisplayName = "Reload", BaseCost = 60, MaxLevel = 8, PerLevel = 0.08 },
}
Config.UpgradeCostGrowth = 1.6
Config.MvpUpgradeCap = 5
function Config.UpgradeMaxLevel(id: string): number
	local def = Config.Upgrades[id]
	return if Config.MvpUpgradeCap then math.min(def.MaxLevel, Config.MvpUpgradeCap) else def.MaxLevel
end
function Config.UpgradeCost(id: string, currentLevel: number): number?
	local def = Config.Upgrades[id]
	if not def or currentLevel >= Config.UpgradeMaxLevel(id) then
		return nil
	end
	return math.floor(def.BaseCost * Config.UpgradeCostGrowth ^ currentLevel + 0.5)
end
Config.Zones = {
	[1] = { Name = "Main Street", Stars = 0, PayMultiplier = 1 },
	[2] = { Name = "Suburbs", Stars = 30, PayMultiplier = 2.5 },
	[3] = { Name = "Harbor", Stars = 150, PayMultiplier = 6 },
	[4] = { Name = "Downtown Rooftops", Stars = 500, PayMultiplier = 15 },
	[5] = { Name = "Mountain Observatory", Stars = 1500, PayMultiplier = 40 },
}
Config.LauncherTiers.Relay = { DisplayName = "Relay Slingshot", Range = 120, Cost = 0, RequiresZone = 1, Order = 1, AlwaysOwned = true, RelayOnly = true }
Config.Catch = { Radius = 7, MinFlightTime = 0.4, HoldWalkSpeed = 12, RelayWindow = 3, ComboPerLink = 0.25, ComboMaxLinks = 4 }
Config.Economy = { DoubleCashGamePassId = 0 }
return Config
