-- The rebirth upgrades. Every rebirth gives 1 point; a level costs Cost points. They are never
-- wiped. Each is saved, and mirrored to a player attribute, under its id. Util/Perks reads them.
return {
	Order = { "PerkMoney", "PerkLuck", "PerkSpeed", "PerkCash", "PerkFloor" },

	PerkMoney = { Name = "Golden Touch", Max = 5, Cost = 1, Each = 0.25, Line = function(level) return "Income +" .. level * 25 .. "%" end },
	PerkLuck = { Name = "Lucky Charm", Max = 5, Cost = 1, Each = 0.2, Line = function(level) return "Safe luck +" .. level * 20 .. "%" end },
	PerkSpeed = { Name = "Turbo Legs", Max = 3, Cost = 2, Each = 0.05, Line = function(level) return "Speed +" .. level * 5 .. "%" end },
	PerkCash = { Name = "Head Start", Max = 3, Cost = 1, Cash = { 2_000, 10_000, 40_000 }, Line = function(level)
		return "Each rebirth starts with $" .. ({ "0", "2K", "10K", "40K" })[level + 1]
	end },
	PerkFloor = { Name = "Keep Floors", Max = 3, Cost = 2, Line = function(level) return "Always start on floor " .. 1 + level end },
}
