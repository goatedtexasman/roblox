--[[
	What can be inside a safe.
	Rarities: rolled from the last entry back to the first. OneIn is the chance at luck 1.
	Items: Income is cash per second on a pedestal. Parts draws the model:
	       { shape, size, offset, color, material? }
	To add an item, add one row to Items. Nothing else needs to change.
]]
local C = Color3.fromRGB
local V = Vector3.new

local Loot = {}

Loot.Rarities = {
	{ Id = "Common", OneIn = 1, Color = C(215, 220, 230) },
	{ Id = "Uncommon", OneIn = 4, Color = C(95, 220, 100) },
	{ Id = "Rare", OneIn = 14, Color = C(70, 155, 255) },
	{ Id = "Epic", OneIn = 60, Color = C(185, 90, 255) },
	{ Id = "Legendary", OneIn = 350, Color = C(255, 180, 35) },
	{ Id = "Mythic", OneIn = 2_500, Color = C(255, 65, 95) },
	{ Id = "Secret", OneIn = 20_000, Color = C(255, 120, 245) },
}

Loot.Items = {
	{ Id = "Sock", Name = "Lost Sock", Rarity = "Common", Income = 1, Parts = {
		{ "Block", V(1.1, 2.4, 1), V(0, 0.4, 0), C(245, 245, 245) },
		{ "Block", V(1.1, 0.9, 2.2), V(0, -0.8, -0.6), C(245, 245, 245) },
		{ "Block", V(1.2, 0.35, 1.1), V(0, 1.3, 0), C(235, 70, 70) } } },
	{ Id = "Duck", Name = "Rubber Duck", Rarity = "Common", Income = 2, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, -0.3, 0), C(255, 215, 40) },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 1.1, -0.6), C(255, 215, 40) },
		{ "Block", V(0.6, 0.25, 0.6), V(0, 1, -1.4), C(255, 130, 30) } } },
	{ Id = "Toaster", Name = "Haunted Toaster", Rarity = "Uncommon", Income = 5, Parts = {
		{ "Block", V(2.6, 1.8, 1.5), V(0, 0, 0), C(185, 195, 205), Enum.Material.Metal },
		{ "Block", V(1.7, 1, 0.3), V(0, 1.1, 0), C(205, 145, 80) },
		{ "Ball", V(0.4, 0.4, 0.4), V(-0.5, 0.2, -0.75), C(255, 40, 40), Enum.Material.Neon },
		{ "Ball", V(0.4, 0.4, 0.4), V(0.5, 0.2, -0.75), C(255, 40, 40), Enum.Material.Neon } } },
	{ Id = "Gnome", Name = "Angry Gnome", Rarity = "Uncommon", Income = 8, Parts = {
		{ "Block", V(1.6, 1.4, 1.2), V(0, -0.6, 0), C(50, 110, 220) },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 0.6, 0), C(250, 200, 160) },
		{ "Block", V(1.1, 0.9, 0.4), V(0, 0.1, -0.6), C(250, 250, 250) },
		{ "Block", V(1.2, 0.6, 1.2), V(0, 1.3, 0), C(220, 45, 45) },
		{ "Block", V(0.6, 0.9, 0.6), V(0, 2, 0), C(220, 45, 45) } } },
	{ Id = "Arcade", Name = "Tiny Arcade", Rarity = "Rare", Income = 22, Parts = {
		{ "Block", V(1.8, 3, 1.4), V(0, 0, 0), C(60, 45, 120) },
		{ "Block", V(1.4, 1, 0.1), V(0, 0.6, -0.75), C(60, 255, 215), Enum.Material.Neon },
		{ "Block", V(1.8, 0.3, 0.8), V(0, -0.2, -1), C(255, 70, 160) } } },
	{ Id = "Trophy", Name = "Participation Trophy", Rarity = "Rare", Income = 32, Parts = {
		{ "Block", V(1.6, 0.6, 1.6), V(0, -1.2, 0), C(70, 45, 35), Enum.Material.Wood },
		{ "Block", V(0.4, 1, 0.4), V(0, -0.5, 0), C(255, 205, 60), Enum.Material.Metal },
		{ "Ball", V(1.9, 1.9, 1.9), V(0, 0.8, 0), C(255, 205, 60), Enum.Material.Metal },
		{ "Block", V(2.8, 0.3, 0.3), V(0, 0.9, 0), C(255, 205, 60), Enum.Material.Metal } } },
	{ Id = "Pizza", Name = "Radioactive Pizza", Rarity = "Epic", Income = 110, Parts = {
		{ "Block", V(2.8, 0.3, 2.8), V(0, 0, 0), C(225, 165, 85) },
		{ "Block", V(2.4, 0.2, 2.4), V(0, 0.2, 0), C(150, 255, 60), Enum.Material.Neon },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.6, 0.3, 0.6), C(215, 50, 40) },
		{ "Ball", V(0.6, 0.6, 0.6), V(-0.6, 0.3, 0.2), C(215, 50, 40) },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.3, 0.3, -0.7), C(215, 50, 40) } } },
	{ Id = "Robot", Name = "Robot Butler", Rarity = "Epic", Income = 150, Parts = {
		{ "Block", V(1.6, 1.8, 1.2), V(0, -0.4, 0), C(35, 38, 48), Enum.Material.Metal },
		{ "Block", V(1.4, 1.1, 1.1), V(0, 1.1, 0), C(210, 220, 230), Enum.Material.Metal },
		{ "Block", V(1, 0.3, 0.1), V(0, 1.2, -0.6), C(60, 210, 255), Enum.Material.Neon },
		{ "Block", V(0.8, 0.3, 0.1), V(0, 0.3, -0.65), C(230, 40, 60) } } },
	{ Id = "Crown", Name = "Stolen Crown", Rarity = "Legendary", Income = 750, Parts = {
		{ "Block", V(2.4, 0.9, 2.4), V(0, -0.3, 0), C(255, 200, 40), Enum.Material.Metal },
		{ "Block", V(0.5, 1, 0.5), V(0.9, 0.6, 0.9), C(255, 200, 40), Enum.Material.Metal },
		{ "Block", V(0.5, 1, 0.5), V(-0.9, 0.6, 0.9), C(255, 200, 40), Enum.Material.Metal },
		{ "Block", V(0.5, 1, 0.5), V(0.9, 0.6, -0.9), C(255, 200, 40), Enum.Material.Metal },
		{ "Block", V(0.5, 1, 0.5), V(-0.9, 0.6, -0.9), C(255, 200, 40), Enum.Material.Metal },
		{ "Ball", V(0.8, 0.8, 0.8), V(0, -0.2, -1.2), C(255, 40, 80), Enum.Material.Neon } } },
	{ Id = "Dino", Name = "Baby Dino", Rarity = "Legendary", Income = 1_000, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, -0.2, 0.3), C(80, 200, 105) },
		{ "Block", V(1.3, 1.1, 1.6), V(0, 1.3, -0.6), C(80, 200, 105) },
		{ "Block", V(0.6, 0.6, 1.8), V(0, -0.6, 1.8), C(60, 165, 85) },
		{ "Block", V(1.35, 0.2, 0.5), V(0, 1.6, -1), C(25, 25, 25) } } },
	{ Id = "Moon", Name = "Piece of the Moon", Rarity = "Mythic", Income = 6_000, Parts = {
		{ "Ball", V(2.8, 2.8, 2.8), V(0, 0.2, 0), C(225, 230, 255), Enum.Material.Neon },
		{ "Ball", V(0.9, 0.9, 0.9), V(0.7, 0.8, -0.9), C(150, 155, 185) },
		{ "Ball", V(0.7, 0.7, 0.7), V(-0.8, 0, -1), C(150, 155, 185) } } },
	{ Id = "Safe", Name = "A Smaller Safe", Rarity = "Mythic", Income = 8_000, Parts = {
		{ "Block", V(2.4, 2.4, 2.4), V(0, 0, 0), C(255, 65, 95), Enum.Material.Metal },
		{ "Block", V(1.8, 1.8, 0.2), V(0, 0, -1.25), C(120, 20, 40), Enum.Material.Metal },
		{ "Ball", V(0.6, 0.6, 0.6), V(0, 0, -1.4), C(255, 220, 90), Enum.Material.Neon } } },
	{ Id = "Universe", Name = "Pocket Universe", Rarity = "Secret", Income = 75_000, Parts = {
		{ "Ball", V(3, 3, 3), V(0, 0.4, 0), C(40, 10, 80), Enum.Material.Glass },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 0.4, 0), C(255, 120, 245), Enum.Material.Neon },
		{ "Block", V(4.4, 0.15, 0.5), V(0, 0.4, 0), C(120, 240, 255), Enum.Material.Neon },
		{ "Block", V(0.5, 0.15, 4.4), V(0, 0.4, 0), C(120, 240, 255), Enum.Material.Neon } } },
}

Loot.ById = {}
Loot.ByRarity = {}
Loot.RarityById = {}
for _, rarity in Loot.Rarities do
	Loot.RarityById[rarity.Id] = rarity
	Loot.ByRarity[rarity.Id] = {}
end
for _, item in Loot.Items do
	Loot.ById[item.Id] = item
	table.insert(Loot.ByRarity[item.Rarity], item)
end

return Loot
