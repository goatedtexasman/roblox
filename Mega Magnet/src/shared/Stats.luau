-- What the bought levels do. No Roblox types, so tests can run it.
local Stats = {}

function Stats.cost(upgrade, level)
	if level >= upgrade.max then
		return nil
	end
	return math.floor(upgrade.base * upgrade.growth ^ level + 0.5)
end

-- A copy of Config with the upgrades applied
function Stats.config(config, levels)
	local made = table.clone(config)
	local engine = levels.engine or 0
	local winch = levels.winch or 0
	made.TopSpeed = config.TopSpeed * (1 + 0.08 * engine)
	made.Acceleration = config.Acceleration * (1 + 0.1 * engine)
	made.MassHandling = config.MassHandling * (1 + 0.5 * winch)
	made.MassSpeed = config.MassSpeed * (1 + 0.5 * winch)
	made.Damping = config.Damping * (1 + 0.6 * (levels.steady or 0))
	made.CrashLoses = config.CrashLoses - 0.03 * (levels.grip or 0)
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
