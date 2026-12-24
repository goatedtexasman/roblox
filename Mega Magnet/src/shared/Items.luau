-- need = how many things must already be stuck before this one will lift
-- level = Magnet upgrade it takes to lift it at all
local function item(name, value, mass, x, y, z, need, color, level)
	return { name = name, value = value, mass = mass, x = x, y = y, z = z, need = need, color = color, level = level or 0 }
end

return {
	Cone = item("Cone", 5, 3, 3, 4, 3, 0, { 240, 130, 30 }),
	Bin = item("Bin", 8, 6, 4, 5, 4, 0, { 90, 140, 90 }),
	Mailbox = item("Mailbox", 10, 8, 3, 6, 4, 0, { 60, 90, 200 }),
	Bench = item("Bench", 25, 18, 9, 4, 4, 2, { 150, 100, 60 }),
	Cow = item("Cow", 40, 25, 8, 6, 4, 2, { 240, 240, 240 }),
	Car = item("Car", 100, 60, 8, 6, 14, 4, { 200, 60, 60 }),
	Truck = item("Truck", 250, 120, 10, 10, 20, 8, { 230, 190, 40 }),
	Shed = item("Shed", 600, 200, 16, 14, 16, 12, { 130, 110, 160 }),
	House = item("House", 2000, 320, 22, 18, 22, 10, { 235, 140, 90 }, 2),
	Ship = item("Ship", 6000, 450, 44, 16, 18, 14, { 60, 170, 170 }, 4),
	Statue = item("Golden Statue", 20000, 600, 16, 40, 16, 16, { 255, 205, 40 }, 6),
}
