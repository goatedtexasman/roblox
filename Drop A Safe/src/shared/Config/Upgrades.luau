-- Upgrades sold in the shop. Cost(level) is the price of going from level to level + 1.
local LIFT_COSTS = { 1_800, 35_000, 110_000, 300_000, 700_000, 2_000_000 }

return {
	Order = { "Lift", "Strength", "Slots" },
	Lift = {
		Name = "Tower Lift", Blurb = "Reach a higher floor. Higher drops are luckier.",
		Start = 1, Max = 7,
		Cost = function(level) return LIFT_COSTS[level] end,
	},
	Strength = {
		Name = "Strength", Blurb = "Walk faster while hauling a safe.",
		Start = 0, Max = 15,
		Cost = function(level) return math.floor(200 * 1.4 ^ level) end,
	},
	Slots = {
		Name = "Pedestals", Blurb = "Show off (and earn from) one more item.",
		Start = 4, Max = 10,
		Cost = function(level) return math.floor(700 * 4 ^ (level - 4)) end,
	},
	Rebirth = {
		Cost = function(rebirths) return 16_000_000 * 2.5 ^ rebirths end,
		IncomeBonus = 0.5, -- +50% income per rebirth
	},
}
