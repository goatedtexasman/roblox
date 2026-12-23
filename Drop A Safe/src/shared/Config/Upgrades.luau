-- Upgrades sold in the shop. Cost(level) is the price of going from level to level + 1.
local LIFT_COSTS = { 1_800, 12_000, 60_000, 220_000, 700_000, 2_000_000 }

return {
	Order = { "Lift", "Strength", "Slots" },
	Lift = {
		Name = "Tower Lift",
		Start = 1, Max = 7,
		Cost = function(level) return LIFT_COSTS[level] end,
	},
	Strength = {
		Name = "Strength",
		Start = 0, Max = 15,
		Cost = function(level) return math.floor(200 * 1.4 ^ level) end,
	},
	Slots = {
		Name = "Pedestals",
		Start = 4, Max = 10,
		Cost = function(level) return math.floor(700 * 4 ^ (level - 4)) end,
	},
	Rebirth = {
		-- The first one comes after about 12 minutes, so new players reach it in one visit.
		-- Each one after that takes longer than the last.
		Cost = function(rebirths) return 120_000 * 3 ^ rebirths end,
		IncomeBonus = 0.5, -- +50% income per rebirth
	},
}
