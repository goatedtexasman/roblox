-- Paint jobs for the helicopter, and what each magnet level is called and looks like
local function paint(id, name, price, r, g, b)
	return { id = id, name = name, price = price, color = { r, g, b } }
end

return {
	paints = {
		paint("rust", "Old Rust", 0, 140, 95, 70),
		paint("red", "Fire Red", 150, 200, 55, 50),
		paint("blue", "Sky Blue", 150, 60, 140, 220),
		paint("green", "Army Green", 400, 90, 120, 70),
		paint("black", "Night Black", 1500, 40, 40, 45),
		paint("gold", "Solid Gold", 25000, 255, 200, 40),
	},
	-- Level 0 first
	magnets = {
		{ "Trash Magnet", { 120, 90, 75 } },
		{ "Shop Magnet", { 200, 50, 50 } },
		{ "Yard Magnet", { 230, 130, 40 } },
		{ "Truck Magnet", { 230, 200, 50 } },
		{ "Crane Magnet", { 80, 170, 90 } },
		{ "Dock Magnet", { 60, 140, 220 } },
		{ "Monster Magnet", { 150, 80, 200 } },
		{ "Mega Magnet", { 255, 205, 40 } },
	},
}
