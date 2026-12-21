--[[
	Config (ReplicatedStorage.Shared.Config)
	All gameplay tuning in one place, shared by server and client so the UI shows
	the same numbers the server uses. Names and first-pass numbers follow the
	"Fragile Express: Game Design Doc" (2026-12-08). Anything marked GUESS is a
	scripting choice the doc does not pin down.
]]

local Config = {}

-- MapBuilder builds the greybox Depot, Main Street (Zone 1) and Suburbs
-- (Zone 2) at server start when nothing in the place is tagged "Launcher".
-- Turn off once a hand-built map with the same tags is in the place.
Config.BuildMapIfEmpty = true

-- Zones with content in this build. Zone progress UI stops here.
Config.MvpMaxZone = 2

-- Bare-bones debug HUD (DevHUD.client) so the loop can be tested before the
-- real UI lands. Turn off when the UI team's ScreenGuis are in.
Config.ShowDevHUD = false

-- CollectionService tags.
Config.Tags = {
	Launcher = "Launcher", -- Model with parts Base + Barrel. Attribute Tier = "Slingshot" | "Cannon" | "MegaCannon"
	OrderBoard = "OrderBoard", -- BasePart with the "Orders" prompt
	DropZone = "DropZone", -- BasePart at the zone centre. Attributes: Zone (number), DestinationName (string)
	SoftSurface = "SoftSurface", -- hay bales, awnings, trampolines, pools: halve damage
	ZoneGate = "ZoneGate", -- BasePart blocking the walk into a zone. Attribute Zone (number). Opens client-side when unlocked.
}

-- Package rarity tiers (design doc "Package rarity tiers"). Rolled on top of
-- the package type for every order. Integrity is a multiplier on the type's.
Config.Rarities = {
	{ Name = "Common", Chance = 0.70, Pay = 1, Integrity = 1, Color = Color3.fromRGB(200, 200, 200) },
	{ Name = "Uncommon", Chance = 0.20, Pay = 1.5, Integrity = 1, Color = Color3.fromRGB(90, 220, 100) },
	{ Name = "Rare", Chance = 0.07, Pay = 2.5, Integrity = 0.9, Color = Color3.fromRGB(70, 150, 255) },
	{ Name = "Epic", Chance = 0.025, Pay = 5, Integrity = 0.8, Color = Color3.fromRGB(180, 90, 255) },
	{ Name = "Legendary", Chance = 0.005, Pay = 10, Integrity = 0.7, Color = Color3.fromRGB(255, 200, 40) },
}

function Config.RarityDef(name: string?): any
	for _, r in Config.Rarities do
		if r.Name == name then
			return r
		end
	end
	return Config.Rarities[1]
end

-- Catch Net and catch-and-relay combos (CrewService / ComboTracker).
Config.Catch = {
	Radius = 7, -- package passing this close to a Catch Net holder is caught
	MinFlightTime = 0.4, -- no catching right out of the muzzle
	HoldWalkSpeed = 12, -- catcher walk speed while holding a package
	RelayWindow = 3, -- seconds after a catch to get into a Relay Slingshot (GUESS: to enter it, not to fire)
	ComboPerLink = 0.25, -- +25% pay per relay link
	ComboMaxLinks = 4,
}

-- OnboardingFlow (instant first launch).
Config.Onboarding = {
	Enabled = true,
	Pitch = 45, -- locked aim for the first shot
	PowerAssist = 0.85, -- first shot's power is pulled this much toward the ideal (GUESS, invisible help)
	ReplayInStudio = true, -- Studio playtests always start with the tutorial shot (no effect live)
	TutorialRadiusScale = 1.8, -- the tutorial pad counts a landing this many radii out (GUESS)
	BoardPanDelay = 1.6, -- camera pan to the Order Board, then the board opens
}

-- DeliveryResult enum (design doc). Pay is a multiplier on the payout.
Config.DeliveryResults = {
	-- checked top to bottom against integrity fraction left
	{ Name = "Perfect", MinFraction = 0.80, Pay = 1.25, Stars = 3 },
	{ Name = "Good", MinFraction = 0.40, Pay = 1.00, Stars = 2 },
	{ Name = "Dented", MinFraction = 0.0001, Pay = 0.50, Stars = 1 },
	{ Name = "Broken", MinFraction = 0, Pay = 0.10, Stars = 0 }, -- comedy payout, gtxm 2026-12-08; no bonuses
}
Config.MissedResult = { Name = "Missed", Pay = 0, Stars = 0 }

-- PackageData (design doc table). Weight sets density.
-- Rule: nil | "TimeLimit" | "UprightOnly" | "NeedsCannon"
Config.PackageData = {
	Socks = {
		DisplayName = "Box of Socks",
		Integrity = 100,
		Weight = "Light",
		BasePay = 20,
		MinZone = 1,
		Size = Vector3.new(2, 1.6, 2),
		Color = Color3.fromRGB(196, 160, 110),
	},
	Pizza = {
		DisplayName = "Pizza",
		Integrity = 60,
		Weight = "Light",
		BasePay = 35,
		MinZone = 1,
		Rule = "TimeLimit",
		TimeLimit = 60, -- GUESS: timed from accepting the order (doc says "of launch")
		Size = Vector3.new(2.4, 0.5, 2.4),
		Color = Color3.fromRGB(230, 200, 150),
	},
	FishTank = {
		DisplayName = "Fish Tank",
		Integrity = 40,
		Weight = "Medium",
		BasePay = 60,
		MinZone = 2,
		Rule = "UprightOnly",
		Size = Vector3.new(3, 2, 1.8),
		Color = Color3.fromRGB(120, 190, 230),
		Transparency = 0.4,
	},
	China = {
		DisplayName = "Grandma's China",
		Integrity = 25,
		Weight = "Medium",
		BasePay = 90,
		MinZone = 2,
		Size = Vector3.new(2, 2, 2),
		Color = Color3.fromRGB(240, 240, 255),
	},
	-- Zone 3 packages: data only, no Zone 3 in the MVP map.
	EggCrate = {
		DisplayName = "Egg Crate",
		Integrity = 15,
		Weight = "Light",
		BasePay = 120,
		MinZone = 3,
		Size = Vector3.new(2.4, 1.2, 1.8),
		Color = Color3.fromRGB(245, 235, 210),
	},
	GrandPiano = {
		DisplayName = "Grand Piano",
		Integrity = 80,
		Weight = "Heavy",
		BasePay = 150,
		MinZone = 3,
		Rule = "NeedsCannon",
		Size = Vector3.new(5, 3, 6),
		Color = Color3.fromRGB(20, 20, 20),
	},
}

Config.WeightDensity = { Light = 0.4, Medium = 0.9, Heavy = 3 } -- GUESS

Config.Damage = {
	-- damage = (impact speed - SafeImpact) x DamagePerStud, never below 0.
	-- "Impact speed" = sudden change in velocity within one physics step.
	SafeImpact = 50, -- doc says 20; raised to 50 by gtxm 2026-12-21 (soft pads + gentler damage). Tune in playtest.
	DamagePerStud = 1.5,
	SoftSurfaceMultiplier = 0.5,
	CrashMatMultiplier = 0.25, -- Drop Zone crash mats (part attribute SoftMultiplier). Zone review 3: back to 0.25 after the 522aa15 fix; best-angle shots take about 4-17 damage on Main Street, 12-31 in the Suburbs. Tune in playtest.
	TutorialMatMultiplier = 0.1, -- the onboarding Hay Field pad, so the first shot lands Perfect (~94%)
	CarriedMultiplier = 0.5, -- package carried by a self-launching player
	LaunchGrace = 0.15, -- seconds after launch with no damage
	MinDamageToReport = 1,
}

Config.DropZone = {
	Radius = 6, -- "12-stud circle" read as 12 studs across (GUESS)
	BullseyeRadius = 1.5, -- "3-stud bullseye" read as 3 studs across (GUESS)
	Height = 12, -- how far above the zone centre still counts
	BullseyeBonus = 0.20,
	SettleWindow = 5, -- must rest inside within 5 s of first touch
	RestSpeed = 1.5, -- "at rest" = slower than this...
	RestTime = 0.5, -- ...for this long (GUESS)
	MissedDespawn = 10,
	MaxFlightTime = 20, -- safety: never touched anything
}

Config.Orders = {
	OffersPerPlayer = 3,
	OfferRefresh = 0, -- seconds before a used offer slot refills (0 = right away)
	MaxCrew = 4,
	CrewBonusPerMember = 0.10,
	CrewBonusMax = 0.30,
	RewardPerStudGuess = 0, -- GUESS hook: extra pay per stud from Depot, off for now
}

-- Zones (design doc). Unlock by lifetime Stars. MVP has Zones 1 and 2.
Config.Zones = {
	[1] = { Name = "Main Street", Stars = 0, PayMultiplier = 1 },
	[2] = { Name = "Suburbs", Stars = 30, PayMultiplier = 2.5 },
	[3] = { Name = "Harbor", Stars = 150, PayMultiplier = 6, NeedsLauncher = "Cannon" },
	[4] = { Name = "Downtown Rooftops", Stars = 500, PayMultiplier = 15 },
	[5] = { Name = "Mountain Observatory", Stars = 1500, PayMultiplier = 40, NeedsLauncher = "MegaCannon" },
}

-- LauncherSystem
Config.Launcher = {
	PitchMin = 10,
	PitchMax = 75,
	YawLimit = 80, -- GUESS: doc only limits the vertical angle
	MeterFillTime = 1.5, -- 0 -> 100% in 1.5 s, then bounces back
	MinPower = 0.08,
	BaseCooldown = 4, -- reload per launcher
	MaxChargeTime = 10,
	PreviewFraction = 0.30, -- of the arc shown at Aim Assist 0
	SelfLaunchSpeedMultiplier = 1,
	UseRange = 14,
}

-- Launcher tiers. Range is the flat-ground range at 45 degrees and full power;
-- launch speed is derived as sqrt(range * gravity).
Config.LauncherTiers = {
	Slingshot = { DisplayName = "Slingshot", Range = 120, Cost = 0, RequiresZone = 1, Order = 1 },
	-- Free for everyone; Package mode only fires a package the operator just caught.
	Relay = { DisplayName = "Relay Slingshot", Range = 160, Cost = 0, RequiresZone = 1, Order = 1, AlwaysOwned = true, RelayOnly = true },
	Cannon = { DisplayName = "Cannon", Range = 300, Cost = 1500, RequiresZone = 2, Order = 2 },
	MegaCannon = { DisplayName = "Mega Cannon", Range = 800, Cost = 40000, RequiresZone = 4, Order = 3 },
}

-- UpgradeService. cost of level L = BaseCost x 1.6^(L-1); levels start at 0.
Config.Upgrades = {
	Power = { DisplayName = "Power", BaseCost = 50, MaxLevel = 10, PerLevel = 0.08 }, -- +8% range
	AimAssist = { DisplayName = "Aim Assist", BaseCost = 75, MaxLevel = 7, PerLevel = 0.10 }, -- +10% arc shown
	BubbleWrap = { DisplayName = "Bubble Wrap", BaseCost = 100, MaxLevel = 10, PerLevel = 6 }, -- +6 Integrity
	Reload = { DisplayName = "Reload", BaseCost = 60, MaxLevel = 8, PerLevel = 0.08 }, -- -8% cooldown
}
Config.UpgradeCostGrowth = 1.6
Config.MvpUpgradeCap = 5 -- MVP caps every track at level 5. Set nil to use MaxLevel.

function Config.UpgradeMaxLevel(id: string): number
	local def = Config.Upgrades[id]
	return if Config.MvpUpgradeCap then math.min(def.MaxLevel, Config.MvpUpgradeCap) else def.MaxLevel
end

-- Cost to go from currentLevel to currentLevel + 1, or nil at max.
function Config.UpgradeCost(id: string, currentLevel: number): number?
	local def = Config.Upgrades[id]
	if not def or currentLevel >= Config.UpgradeMaxLevel(id) then
		return nil
	end
	return math.floor(def.BaseCost * Config.UpgradeCostGrowth ^ currentLevel + 0.5)
end

Config.Ragdoll = {
	RecoverStillTime = 2, -- recover after 2 s of being still
	StillSpeed = 2.5,
	MaxTime = 12,
}

Config.Economy = {
	StartingCash = 0,
	DoubleCashGamePassId = 0, -- set to the real pass id; 0 = disabled
}

Config.Data = {
	StoreName = "FragileExpress_v1",
	AutosaveInterval = 120,
}

return Config
