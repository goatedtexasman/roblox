-- Run from this folder: luau tests/shared.test.luau
local Config = require("../src/shared/Config")
local Items = require("../src/shared/Items")
local Haul = require("../src/shared/Haul")
local Swing = require("../src/shared/Swing")

local failed = 0
local function check(name, ok)
	if not ok then
		failed += 1
	end
	print((ok and "PASS " or "FAIL ") .. name)
end

local function fly(mass, seconds, input, dt)
	local s = Swing.new(0, 0)
	for _ = 1, math.floor(seconds / dt + 0.5) do
		Swing.step(s, dt, input, 0, false, mass, Config)
	end
	return s
end

local light, heavy = fly(0, 1, 1, 1 / 60), fly(300, 1, 1, 1 / 60)
check("a heavy haul flies slower", heavy.vx < light.vx)
check("the magnet lags behind when speeding up", light.ox < 0)
check("frame rate barely changes the flight", math.abs(fly(100, 2, 1, 1 / 30).x - fly(100, 2, 1, 1 / 144).x) < 3)

local s = fly(100, 2, 1, 1 / 60)
for _ = 1, 60 * 30 do
	Swing.step(s, 1 / 60, 0, 0, false, 100, Config)
end
check("the swing settles when you stop", math.abs(s.ox) < 1 and math.abs(s.vx) < 0.1)

for _ = 1, 120 do
	Swing.step(s, 1 / 60, 0, 0, true, 0, Config)
end
local _, y = Swing.magnet(s, Config.Cruise, 2)
check("a lowered magnet reaches the ground", y < 5)

check("more things, bigger multiplier", Haul.value(Items, { "Bin", "Bin" }, 0.15) > 2 * Items.Bin.value)
check("the ball grows", Haul.radius(Items, { "Car", "Car" }) > Haul.radius(Items, { "Car" }))
local reachable, have = true, 0
for _, id in { "Cone", "Bin", "Bench", "Cow", "Car", "Car", "Car", "Car", "Truck", "Truck", "Truck", "Truck", "Shed" } do
	reachable = reachable and have >= Items[id].need
	have += 1
end
check("every size can be reached", reachable)
local Upgrades = require("../src/shared/Upgrades")
local Stats = require("../src/shared/Stats")
check("upgrades get dearer then stop", Stats.cost(Upgrades[1], 1) > Stats.cost(Upgrades[1], 0) and Stats.cost(Upgrades[1], Upgrades[1].max) == nil)
check("a house is locked without the magnet", Stats.blocked(Items.House, 30, {}) ~= nil)
check("the magnet unlocks a house", Stats.blocked(Items.House, 30, { strength = 2 }) == nil)
check("the magnet lifts things sooner", Stats.need(Items.Car, { strength = 3 }) < Items.Car.need)
local upgraded = Stats.config(Config, { engine = 6, winch = 6, steady = 5, grip = 5 })
check("upgrades help flying", upgraded.TopSpeed > Config.TopSpeed and upgraded.Damping > Config.Damping)
check("grip still loses something", upgraded.CrashLoses > 0 and upgraded.CrashLoses < Config.CrashLoses)
check("flight settings are left alone", Config.TopSpeed == 48)
check("a winch carries weight better", upgraded.MassSpeed > Config.MassSpeed)
local Looks = require("../src/shared/Looks")
check("every magnet level has a magnet", #Looks.magnets == Upgrades[1].max + 1)
assert(failed == 0, failed .. " failed")
