-- What the bought levels do. No Roblox types, so tests can run it.
local Stats = {}

-- The mechanic's work costs more on a better helicopter
function Stats.cost(upgrade, level, tier)
	if level >= upgrade.max then
		return nil
	end
	local dearer = upgrade.vendor == "mechanic" and 4 ^ (tier or 0) or 1
	return math.floor(upgrade.base * upgrade.growth ^ level * dearer + 0.5)
end

-- True when nothing is left to do to this helicopter
function Stats.maxed(upgrades, levels)
	for _, upgrade in upgrades do
		if upgrade.vendor == "mechanic" and (levels[upgrade.id] or 0) < upgrade.max then
			return false
		end
	end
	return true
end

-- A copy of Config for this helicopter and its upgrades
function Stats.config(config, levels, helis)
	local made = table.clone(config)
	local heli = helis[(levels.heli or 0) + 1] or helis[#helis]
	local engine = levels.engine or 0
	local winch = 1 + 0.3 * (levels.winch or 0)
	made.TopSpeed = config.TopSpeed * heli.speed * (1 + 0.02 * engine)
	made.Acceleration = config.Acceleration * heli.pull * (1 + 0.025 * engine)
	made.MassHandling = config.MassHandling * heli.carry * winch
	made.MassSpeed = config.MassSpeed * heli.carry * winch
	made.Damping = config.Damping * heli.steady * (1 + 0.08 * (levels.steady or 0))
	made.CrashLoses = heli.loses - 0.008 * (levels.grip or 0)
	return made
end

function Stats.pay(value, levels)
	return math.floor(value * (1 + 0.2 * (levels.dealer or 0)) + 0.5)
end

-- How many things must already be stuck before this one lifts
function Stats.need(item, levels)
	return math.max(0, item.need - (levels.strength or 0))
end

-- Nil when the item lifts now, otherwise what is missing
function Stats.blocked(item, count, levels)
	if (levels.strength or 0) < item.level then
		return `needs Magnet Lv {item.level}`
	end
	local missing = Stats.need(item, levels) - count
	if missing > 0 then
		return `is too heavy. Stick {missing} more first`
	end
	return nil
end

return Stats
