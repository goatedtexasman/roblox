--[[
	Everything sold in the Upgrades menu, and where it sits in the tree.

	A stat is a number that goes up: Start is what everyone has, Max is the end, and Cost(level) is
	the price of going from level to level + 1. Each is saved, and mirrored to a player attribute,
	under its id. What a level does is worked out in Util/Stats.
	Ability = true: bought once (0 to 1) and kept through rebirths.

	A node is one hexagon in the menu. It holds the levels of its stat from where the last node of
	that stat stopped up to To, and opens when the node in After is finished. At is { q, r }: q counts
	columns to the right, r counts steps down, and every column to the right sits half a step lower.
	Moving a hexagon only takes a new At; it should touch the node it comes After.
	Rules for nodes are in Util/Tree. tools/simulate.js reads this file too, so keep one node per line.
]]
local LIFT_COSTS = { 1_800, 12_000, 60_000, 220_000, 700_000, 2_000_000 }

local Upgrades = {
	Order = { "Lift", "Strength", "Slots", "Payday", "Luck", "Shoes", "Stamina", "Express", "Twin", "SecondWind", "Zip" },

	Lift = {
		Name = "Tower Lift", Color = Color3.fromRGB(60, 215, 235),
		Start = 1, Max = 7,
		Cost = function(level) return LIFT_COSTS[level] end,
	},
	Strength = {
		Name = "Strength", Color = Color3.fromRGB(245, 95, 80),
		Start = 0, Max = 15,
		Cost = function(level) return math.floor(200 * 1.4 ^ level) end,
	},
	Slots = {
		Name = "Pedestals", Color = Color3.fromRGB(190, 130, 255),
		Start = 4, Max = 10,
		Cost = function(level) return math.floor(700 * 4 ^ (level - 4)) end,
	},
	Payday = {
		Name = "Payday", Color = Color3.fromRGB(85, 215, 95),
		Start = 0, Max = 10,
		Each = 0.1, -- +10% income
		Cost = function(level) return math.floor(1_200 * 2.1 ^ level) end,
	},
	Luck = {
		Name = "Luck", Color = Color3.fromRGB(255, 205, 60),
		Start = 0, Max = 8,
		Each = 0.1, -- +10% luck on every safe
		Cost = function(level) return math.floor(900 * 2.4 ^ level) end,
	},
	Shoes = {
		Name = "Speed", Color = Color3.fromRGB(255, 150, 50),
		Start = 0, Max = 6,
		Each = 0.04, -- +4% speed, walking, sprinting and hauling
		Cost = function(level) return math.floor(500 * 2.4 ^ level) end,
	},
	Stamina = {
		Name = "Stamina", Color = Color3.fromRGB(255, 150, 50),
		Start = 0, Max = 6,
		Each = 1, -- +1 second of sprinting
		Cost = function(level) return math.floor(400 * 2.2 ^ level) end,
	},

	Express = {
		Name = "Express Lift", Color = Color3.fromRGB(60, 215, 235), Ability = true,
		Start = 0, Max = 1,
		Cost = function(level) return 40_000 end,
	},
	Twin = {
		Name = "Double Drop", Color = Color3.fromRGB(255, 205, 60), Ability = true,
		Start = 0, Max = 1,
		Chance = 0.15, -- of a second item falling out of a safe
		Cost = function(level) return 30_000 end,
	},
	SecondWind = {
		Name = "Second Wind", Color = Color3.fromRGB(255, 150, 50), Ability = true,
		Start = 0, Max = 1,
		Cost = function(level) return 8_000 end,
	},
	Zip = {
		Name = "Zip Home", Color = Color3.fromRGB(190, 130, 255), Ability = true,
		Start = 0, Max = 1,
		Cooldown = 90,
		Cost = function(level) return 25_000 end,
	},

	Rebirth = {
		-- The first one comes after about 13 minutes, so new players reach it in one visit.
		-- Each one after that takes longer than the last.
		Cost = function(rebirths) return 155_000 * 3.6 ^ rebirths end,
		IncomeBonus = 0.5, -- +50% income per rebirth
	},
}

-- The hexagon in the middle, { 0, 0 }, is "Hub". Everyone has it.
Upgrades.Nodes = {
	-- Up: the tower
	{ Id = "Floor2", Stat = "Lift", To = 2, After = "Hub", At = { 0, -1 }, Name = "Floor 2" },
	{ Id = "Floor3", Stat = "Lift", To = 3, After = "Floor2", At = { 0, -2 }, Name = "Floor 3" },
	{ Id = "Floor4", Stat = "Lift", To = 4, After = "Floor3", At = { 0, -3 }, Name = "Floor 4" },
	{ Id = "Floor5", Stat = "Lift", To = 5, After = "Floor4", At = { 0, -4 }, Name = "Floor 5" },
	{ Id = "Floor6", Stat = "Lift", To = 6, After = "Floor5", At = { 0, -5 }, Name = "Floor 6" },
	{ Id = "Floor7", Stat = "Lift", To = 7, After = "Floor6", At = { 0, -6 }, Name = "Top floor" },
	{ Id = "Express", Stat = "Express", To = 1, After = "Floor3", At = { 1, -3 }, Name = "Express Lift" },

	-- Up and right: luck
	{ Id = "Luck1", Stat = "Luck", To = 2, After = "Hub", At = { 1, -1 }, Name = "Penny" },
	{ Id = "Luck2", Stat = "Luck", To = 4, After = "Luck1", At = { 2, -2 }, Name = "Horseshoe" },
	{ Id = "Luck3", Stat = "Luck", To = 6, After = "Luck2", At = { 3, -3 }, Name = "Clover" },
	{ Id = "Luck4", Stat = "Luck", To = 8, After = "Luck3", At = { 4, -4 }, Name = "Jackpot" },
	{ Id = "Twin", Stat = "Twin", To = 1, After = "Luck2", At = { 3, -2 }, Name = "Double Drop" },

	-- Down and right: money
	{ Id = "Payday1", Stat = "Payday", To = 2, After = "Hub", At = { 1, 0 }, Name = "Tip Jar" },
	{ Id = "Payday2", Stat = "Payday", To = 4, After = "Payday1", At = { 2, 0 }, Name = "Price Tags" },
	{ Id = "Payday3", Stat = "Payday", To = 6, After = "Payday2", At = { 3, 0 }, Name = "Gift Shop" },
	{ Id = "Payday4", Stat = "Payday", To = 8, After = "Payday3", At = { 4, 0 }, Name = "Museum" },
	{ Id = "Payday5", Stat = "Payday", To = 10, After = "Payday4", At = { 5, 0 }, Name = "Tourist Trap" },

	-- Down: the base
	{ Id = "Slot5", Stat = "Slots", To = 5, After = "Hub", At = { 0, 1 }, Name = "5 items" },
	{ Id = "Slot6", Stat = "Slots", To = 6, After = "Slot5", At = { 0, 2 }, Name = "6 items" },
	{ Id = "Slot7", Stat = "Slots", To = 7, After = "Slot6", At = { 1, 2 }, Name = "7 items" },
	{ Id = "Slot8", Stat = "Slots", To = 8, After = "Slot7", At = { 1, 3 }, Name = "8 items" },
	{ Id = "Slot9", Stat = "Slots", To = 9, After = "Slot8", At = { 2, 3 }, Name = "9 items" },
	{ Id = "Slot10", Stat = "Slots", To = 10, After = "Slot9", At = { 3, 3 }, Name = "10 items" },
	{ Id = "Zip", Stat = "Zip", To = 1, After = "Slot6", At = { 0, 3 }, Name = "Zip Home" },

	-- Down and left: speed and stamina
	{ Id = "Speed1", Stat = "Shoes", To = 2, After = "Hub", At = { -1, 1 }, Name = "Flip-flops" },
	{ Id = "Speed2", Stat = "Shoes", To = 4, After = "Speed1", At = { -2, 1 }, Name = "Sneakers" },
	{ Id = "Speed3", Stat = "Shoes", To = 6, After = "Speed2", At = { -3, 1 }, Name = "Rocket Boots" },
	{ Id = "Stamina1", Stat = "Stamina", To = 2, After = "Speed1", At = { -2, 2 }, Name = "Big Breath" },
	{ Id = "Stamina2", Stat = "Stamina", To = 4, After = "Stamina1", At = { -3, 3 }, Name = "Iron Lungs" },
	{ Id = "Stamina3", Stat = "Stamina", To = 6, After = "Stamina2", At = { -4, 4 }, Name = "Marathon" },
	{ Id = "SecondWind", Stat = "SecondWind", To = 1, After = "Stamina2", At = { -3, 4 }, Name = "Second Wind" },

	-- Up and left: hauling
	{ Id = "Strength1", Stat = "Strength", To = 3, After = "Hub", At = { -1, 0 }, Name = "Noodle Arms" },
	{ Id = "Strength2", Stat = "Strength", To = 6, After = "Strength1", At = { -2, 0 }, Name = "Gym Pass" },
	{ Id = "Strength3", Stat = "Strength", To = 9, After = "Strength2", At = { -3, 0 }, Name = "Big Lunch" },
	{ Id = "Strength4", Stat = "Strength", To = 12, After = "Strength3", At = { -4, 0 }, Name = "Safe Cracker" },
	{ Id = "Strength5", Stat = "Strength", To = 15, After = "Strength4", At = { -5, 0 }, Name = "Forklift" },
}

return Upgrades
