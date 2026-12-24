-- What a list of stuck items weighs, is worth and looks like. No Roblox types, so tests can run it.
local Haul = {}

local function sum(items, haul, field)
	local total = 0
	for _, id in haul do
		total += items[id][field]
	end
	return total
end

function Haul.mass(items, haul)
	return sum(items, haul, "mass")
end

function Haul.multiplier(haul, bonus)
	return 1 + bonus * math.max(0, #haul - 1)
end

function Haul.value(items, haul, bonus)
	return math.floor(sum(items, haul, "value") * Haul.multiplier(haul, bonus) + 0.5)
end

-- Radius of the ball: grows with the cube root of everything in it
function Haul.radius(items, haul)
	local volume = 0
	for _, id in haul do
		local item = items[id]
		volume += item.x * item.y * item.z
	end
	return 2 + 0.55 * volume ^ (1 / 3)
end

-- Where piece number i sits, as a direction from the middle of the ball
function Haul.direction(i)
	local y = 1 - 2 * ((i * 0.618034) % 1)
	local flat = math.sqrt(1 - y * y)
	local angle = i * 2.399963
	return flat * math.cos(angle), y, flat * math.sin(angle)
end

return Haul
