-- The helicopters, worst first. Max out the mechanic's upgrades and Dot will sell you the next one,
-- which beats the old one fully upgraded. Multipliers are on the numbers in Config.
local function heli(name, price, speed, pull, carry, steady, loses, size)
	return { name = name, price = price, speed = speed, pull = pull, carry = carry, steady = steady, loses = loses, size = size }
end

return {
	heli("Old Bucket", 0, 1, 1, 1, 1, 0.25, 1),
	heli("Crop Duster", 8000, 1.15, 1.18, 3, 1.45, 0.2, 1.1),
	heli("Rescue Bird", 40000, 1.32, 1.39, 9, 2.1, 0.15, 1.2),
	heli("Cargo Hauler", 180000, 1.52, 1.64, 27, 3.05, 0.1, 1.35),
	heli("Sky Crane", 800000, 1.75, 1.94, 81, 4.4, 0.05, 1.5),
}
