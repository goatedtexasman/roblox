-- need = how many things must already be stuck before this one will lift
local function item(name, value, mass, x, y, z, need, color)
	return { name = name, value = value, mass = mass, x = x, y = y, z = z, need = need, color = color }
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
}
