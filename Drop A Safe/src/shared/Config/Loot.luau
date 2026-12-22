--[[
	What can be inside a safe.
	Rarities: rolled from the last entry back to the first. OneIn is the chance at luck 1.
	Items: Income is cash per second on a pedestal. Parts draws the model:
	       { shape, size, offset, color, material?, rotation? }
	       Keep it within 2 studs of the middle. The front is -Z. rotation is Vector3 degrees;
	       a Cylinder lies along X, so UP stands it on end (its size.X is then the height).
	To add an item, add one row to Items. Nothing else needs to change, but run
	node tools/simulate.js afterwards: incomes set the pace of the whole game.
]]
local C = Color3.fromRGB
local V = Vector3.new
local M = Enum.Material
local UP = Vector3.new(0, 0, 90)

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
	-- Common
	{ Id = "Sock", Name = "Lost Sock", Rarity = "Common", Income = 1, Parts = {
		{ "Block", V(1.1, 2.4, 1), V(0, 0.4, 0), C(245, 245, 245) },
		{ "Block", V(1.1, 0.9, 2.2), V(0, -0.8, -0.6), C(245, 245, 245) },
		{ "Block", V(1.2, 0.35, 1.1), V(0, 1.3, 0), C(235, 70, 70) } } },
	{ Id = "Banana", Name = "Bruised Banana", Rarity = "Common", Income = 1, Parts = {
		{ "Block", V(1.8, 0.9, 0.9), V(0, -0.7, 0), C(255, 220, 60) },
		{ "Block", V(1.5, 0.8, 0.8), V(-1.1, -0.2, 0), C(255, 220, 60), M.SmoothPlastic, V(0, 0, -45) },
		{ "Block", V(1.5, 0.8, 0.8), V(1.1, -0.2, 0), C(255, 220, 60), M.SmoothPlastic, V(0, 0, 45) },
		{ "Block", V(0.4, 0.7, 0.4), V(1.6, 0.6, 0), C(105, 75, 40) },
		{ "Block", V(0.6, 0.4, 0.1), V(-0.2, -0.6, -0.45), C(140, 95, 45) } } },
	{ Id = "Rock", Name = "Grumpy Rock", Rarity = "Common", Income = 2, Parts = {
		{ "Ball", V(2.6, 2.6, 2.6), V(0, -0.2, 0), C(135, 140, 150), M.Slate },
		{ "Ball", V(0.7, 0.7, 0.7), V(-0.5, 0.2, -1.1), C(255, 255, 255) },
		{ "Ball", V(0.7, 0.7, 0.7), V(0.5, 0.2, -1.1), C(255, 255, 255) },
		{ "Block", V(0.9, 0.25, 0.3), V(-0.5, 0.5, -1.35), C(50, 50, 60), M.SmoothPlastic, V(0, 0, -20) },
		{ "Block", V(0.9, 0.25, 0.3), V(0.5, 0.5, -1.35), C(50, 50, 60), M.SmoothPlastic, V(0, 0, 20) },
		{ "Block", V(1, 0.2, 0.3), V(0, -0.6, -1.2), C(50, 50, 60) } } },
	{ Id = "Duck", Name = "Rubber Duck", Rarity = "Common", Income = 2, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, -0.3, 0), C(255, 215, 40) },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 1.1, -0.6), C(255, 215, 40) },
		{ "Block", V(0.6, 0.25, 0.6), V(0, 1, -1.4), C(255, 130, 30) } } },
	{ Id = "Sandwich", Name = "Soggy Sandwich", Rarity = "Common", Income = 3, Parts = {
		{ "Block", V(2.8, 0.6, 2.8), V(0, -0.9, 0), C(230, 185, 120) },
		{ "Block", V(3.1, 0.25, 3.1), V(0, -0.5, 0), C(110, 205, 80) },
		{ "Block", V(2.9, 0.3, 2.9), V(0, -0.2, 0), C(240, 130, 140) },
		{ "Block", V(3, 0.2, 3), V(0, 0.05, 0), C(255, 210, 60) },
		{ "Block", V(2.8, 0.6, 2.8), V(0, 0.45, 0), C(230, 185, 120) },
		{ "Ball", V(0.6, 0.6, 0.6), V(0, 0.9, 0), C(95, 130, 50) } } },
	{ Id = "Cone", Name = "Borrowed Traffic Cone", Rarity = "Common", Income = 3, Parts = {
		{ "Block", V(3, 0.4, 3), V(0, -1.6, 0), C(255, 115, 30) },
		{ "Cylinder", V(1, 2.1, 2.1), V(0, -0.9, 0), C(255, 115, 30), M.SmoothPlastic, UP },
		{ "Cylinder", V(1, 1.6, 1.6), V(0, 0.1, 0), C(250, 250, 250), M.SmoothPlastic, UP },
		{ "Cylinder", V(1.2, 1, 1), V(0, 1.2, 0), C(255, 115, 30), M.SmoothPlastic, UP } } },

	-- Uncommon
	{ Id = "Cactus", Name = "Huggable Cactus", Rarity = "Uncommon", Income = 5, Parts = {
		{ "Cylinder", V(1.2, 1.9, 1.9), V(0, -1.3, 0), C(205, 105, 65), M.SmoothPlastic, UP },
		{ "Block", V(1.2, 2.5, 1.2), V(0, 0.5, 0), C(70, 180, 85) },
		{ "Block", V(3.2, 0.6, 0.7), V(0, 0.3, 0), C(70, 180, 85) },
		{ "Block", V(0.6, 1.1, 0.7), V(-1.5, 0.9, 0), C(70, 180, 85) },
		{ "Block", V(0.6, 1.1, 0.7), V(1.5, 0.9, 0), C(70, 180, 85) },
		{ "Ball", V(0.8, 0.8, 0.8), V(0, 1.8, 0), C(255, 110, 180) },
		{ "Block", V(0.7, 0.2, 0.1), V(0, 0.8, -0.65), C(30, 45, 35) } } },
	{ Id = "Toaster", Name = "Haunted Toaster", Rarity = "Uncommon", Income = 6, Parts = {
		{ "Block", V(2.6, 1.8, 1.5), V(0, 0, 0), C(185, 195, 205), M.Metal },
		{ "Block", V(1.7, 1, 0.3), V(0, 1.1, 0), C(205, 145, 80) },
		{ "Ball", V(0.4, 0.4, 0.4), V(-0.5, 0.2, -0.75), C(255, 40, 40), M.Neon },
		{ "Ball", V(0.4, 0.4, 0.4), V(0.5, 0.2, -0.75), C(255, 40, 40), M.Neon } } },
	{ Id = "Plunger", Name = "Ceremonial Plunger", Rarity = "Uncommon", Income = 7, Parts = {
		{ "Cylinder", V(0.4, 2.4, 2.4), V(0, -1.6, 0), C(215, 55, 50), M.SmoothPlastic, UP },
		{ "Ball", V(1.8, 1.8, 1.8), V(0, -1, 0), C(215, 55, 50) },
		{ "Cylinder", V(2.4, 0.5, 0.5), V(0, 0.7, 0), C(255, 205, 60), M.Metal, UP },
		{ "Ball", V(0.8, 0.8, 0.8), V(0, 1.6, 0), C(80, 190, 255), M.Neon } } },
	{ Id = "Gnome", Name = "Angry Gnome", Rarity = "Uncommon", Income = 8, Parts = {
		{ "Block", V(1.6, 1.4, 1.2), V(0, -0.6, 0), C(50, 110, 220) },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 0.6, 0), C(250, 200, 160) },
		{ "Block", V(1.1, 0.9, 0.4), V(0, 0.1, -0.6), C(250, 250, 250) },
		{ "Block", V(1.2, 0.6, 1.2), V(0, 1.3, 0), C(220, 45, 45) },
		{ "Block", V(0.6, 0.9, 0.6), V(0, 2, 0), C(220, 45, 45) } } },
	{ Id = "Fish", Name = "Fish With a Job", Rarity = "Uncommon", Income = 9, Parts = {
		{ "Block", V(1.5, 1.7, 2.4), V(0, 0.2, 0), C(255, 140, 40) },
		{ "Block", V(0.4, 1.8, 0.9), V(0, 0.2, 1.5), C(255, 185, 70) },
		{ "Ball", V(0.6, 0.6, 0.6), V(-0.75, 0.6, -0.7), C(20, 20, 25) },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.75, 0.6, -0.7), C(20, 20, 25) },
		{ "Block", V(1.1, 0.7, 0.15), V(0, -0.4, -1.25), C(250, 250, 250) },
		{ "Block", V(0.4, 1.3, 0.2), V(0, -0.8, -1.35), C(45, 75, 200) },
		{ "Block", V(0.5, 1, 1.4), V(1.2, -1.2, 0), C(110, 70, 40) } } },

	-- Rare
	{ Id = "Snowman", Name = "Snowman on Vacation", Rarity = "Rare", Income = 18, Parts = {
		{ "Ball", V(2.4, 2.4, 2.4), V(0, -0.8, 0), C(250, 252, 255) },
		{ "Ball", V(1.7, 1.7, 1.7), V(0, 0.8, 0), C(250, 252, 255) },
		{ "Block", V(1.5, 0.45, 0.3), V(0, 1, -0.75), C(20, 20, 25) },
		{ "Block", V(0.3, 0.3, 0.9), V(0, 0.65, -1), C(255, 130, 30) },
		{ "Cylinder", V(0.2, 2.5, 2.5), V(0, 1.6, 0), C(240, 205, 110), M.SmoothPlastic, UP },
		{ "Cylinder", V(0.5, 1.4, 1.4), V(0, 1.9, 0), C(255, 80, 120), M.SmoothPlastic, UP } } },
	{ Id = "Arcade", Name = "Tiny Arcade", Rarity = "Rare", Income = 21, Parts = {
		{ "Block", V(1.8, 3, 1.4), V(0, 0, 0), C(60, 45, 120) },
		{ "Block", V(1.4, 1, 0.1), V(0, 0.6, -0.75), C(60, 255, 215), M.Neon },
		{ "Block", V(1.8, 0.3, 0.8), V(0, -0.2, -1), C(255, 70, 160) } } },
	{ Id = "Cheese", Name = "Cheese With a Bodyguard", Rarity = "Rare", Income = 24, Parts = {
		{ "Cylinder", V(1.2, 2.6, 2.6), V(-0.6, -1, 0), C(255, 205, 60), M.SmoothPlastic, UP },
		{ "Ball", V(0.7, 0.7, 0.7), V(-1, -0.7, -1.1), C(225, 165, 35) },
		{ "Block", V(1, 2.2, 1), V(1.4, -0.7, 0), C(30, 32, 42) },
		{ "Ball", V(1.1, 1.1, 1.1), V(1.4, 0.9, 0), C(235, 180, 140) },
		{ "Block", V(1.1, 0.35, 0.3), V(1.4, 1, -0.5), C(15, 15, 20) } } },
	{ Id = "Trophy", Name = "Participation Trophy", Rarity = "Rare", Income = 27, Parts = {
		{ "Block", V(1.6, 0.6, 1.6), V(0, -1.2, 0), C(70, 45, 35), M.Wood },
		{ "Block", V(0.4, 1, 0.4), V(0, -0.5, 0), C(255, 205, 60), M.Metal },
		{ "Ball", V(1.9, 1.9, 1.9), V(0, 0.8, 0), C(255, 205, 60), M.Metal },
		{ "Block", V(2.8, 0.3, 0.3), V(0, 0.9, 0), C(255, 205, 60), M.Metal } } },
	{ Id = "Piano", Name = "Piano That Bites", Rarity = "Rare", Income = 30, Parts = {
		{ "Block", V(3.2, 2.8, 1.2), V(0, 0, 0.6), C(45, 35, 45) },
		{ "Block", V(3.2, 0.5, 1.2), V(0, -0.7, -0.6), C(45, 35, 45) },
		{ "Block", V(2.9, 0.4, 0.9), V(0, -0.3, -0.7), C(250, 250, 250) },
		{ "Block", V(2.9, 0.4, 0.4), V(0, 0.4, -0.2), C(250, 250, 250) },
		{ "Block", V(2.9, 0.3, 0.1), V(0, 0.05, -0.05), C(220, 40, 60) },
		{ "Ball", V(0.6, 0.6, 0.6), V(-0.8, 1, -0.1), C(255, 230, 60), M.Neon },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.8, 1, -0.1), C(255, 230, 60), M.Neon } } },

	-- Epic
	{ Id = "Potato", Name = "Disco Potato", Rarity = "Epic", Income = 65, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, -0.8, 0), C(195, 145, 85) },
		{ "Ball", V(1.9, 1.9, 1.9), V(0, 0.3, 0), C(195, 145, 85) },
		{ "Ball", V(1.7, 1.7, 1.7), V(0, 1.2, 0.2), C(150, 60, 200) },
		{ "Block", V(0.8, 0.6, 0.2), V(-0.45, 0.4, -0.95), C(255, 60, 190), M.Neon },
		{ "Block", V(0.8, 0.6, 0.2), V(0.45, 0.4, -0.95), C(60, 230, 255), M.Neon },
		{ "Block", V(0.8, 0.2, 0.2), V(0, -0.5, -1.05), C(90, 50, 30) } } },
	{ Id = "Pizza", Name = "Radioactive Pizza", Rarity = "Epic", Income = 75, Parts = {
		{ "Block", V(2.8, 0.3, 2.8), V(0, 0, 0), C(225, 165, 85) },
		{ "Block", V(2.4, 0.2, 2.4), V(0, 0.2, 0), C(150, 255, 60), M.Neon },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.6, 0.3, 0.6), C(215, 50, 40) },
		{ "Ball", V(0.6, 0.6, 0.6), V(-0.6, 0.3, 0.2), C(215, 50, 40) },
		{ "Ball", V(0.6, 0.6, 0.6), V(0.3, 0.3, -0.7), C(215, 50, 40) } } },
	{ Id = "Volcano", Name = "Desktop Volcano", Rarity = "Epic", Income = 85, Parts = {
		{ "Cylinder", V(1, 3.8, 3.8), V(0, -1.4, 0), C(85, 60, 60), M.Slate, UP },
		{ "Cylinder", V(1, 2.8, 2.8), V(0, -0.5, 0), C(100, 70, 65), M.Slate, UP },
		{ "Cylinder", V(1, 1.8, 1.8), V(0, 0.4, 0), C(115, 80, 70), M.Slate, UP },
		{ "Cylinder", V(0.3, 1.4, 1.4), V(0, 0.9, 0), C(255, 110, 20), M.Neon, UP },
		{ "Block", V(0.6, 1.6, 0.3), V(0, 0.1, -1), C(255, 110, 20), M.Neon },
		{ "Ball", V(0.7, 0.7, 0.7), V(0.4, 1.6, 0), C(255, 190, 40), M.Neon } } },
	{ Id = "Robot", Name = "Robot Butler", Rarity = "Epic", Income = 95, Parts = {
		{ "Block", V(1.6, 1.8, 1.2), V(0, -0.4, 0), C(35, 38, 48), M.Metal },
		{ "Block", V(1.4, 1.1, 1.1), V(0, 1.1, 0), C(210, 220, 230), M.Metal },
		{ "Block", V(1, 0.3, 0.1), V(0, 1.2, -0.6), C(60, 210, 255), M.Neon },
		{ "Block", V(0.8, 0.3, 0.1), V(0, 0.3, -0.65), C(230, 40, 60) } } },
	{ Id = "Saucer", Name = "Double-Parked UFO", Rarity = "Epic", Income = 105, Parts = {
		{ "Cylinder", V(0.6, 4, 4), V(0, -0.4, 0), C(175, 185, 200), M.Metal, UP },
		{ "Cylinder", V(0.5, 2.4, 2.4), V(0, -0.9, 0), C(120, 255, 130), M.Neon, UP },
		{ "Ball", V(2, 2, 2), V(0, 0.3, 0), C(140, 220, 255), M.Glass },
		{ "Ball", V(0.6, 0.6, 0.6), V(-1.3, -0.3, -1.3), C(255, 70, 70), M.Neon },
		{ "Ball", V(0.6, 0.6, 0.6), V(1.3, -0.3, -1.3), C(255, 220, 60), M.Neon },
		{ "Block", V(0.9, 0.7, 0.1), V(0, 0.2, -1.1), C(255, 250, 200) } } },

	-- Legendary
	{ Id = "Cloud", Name = "Pet Thundercloud", Rarity = "Legendary", Income = 260, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, 0.8, 0), C(95, 100, 125) },
		{ "Ball", V(1.7, 1.7, 1.7), V(-1.1, 0.5, 0), C(115, 120, 145) },
		{ "Ball", V(1.7, 1.7, 1.7), V(1.1, 0.5, 0), C(115, 120, 145) },
		{ "Block", V(0.5, 1.2, 0.3), V(0.2, -0.7, 0), C(255, 235, 60), M.Neon, V(0, 0, -25) },
		{ "Block", V(0.5, 1.2, 0.3), V(0.1, -1.5, 0), C(255, 235, 60), M.Neon, V(0, 0, -25) },
		{ "Ball", V(0.4, 0.4, 0.4), V(-0.4, 0.9, -1), C(255, 255, 255), M.Neon },
		{ "Ball", V(0.4, 0.4, 0.4), V(0.4, 0.9, -1), C(255, 255, 255), M.Neon } } },
	{ Id = "Toilet", Name = "Solid Gold Toilet", Rarity = "Legendary", Income = 300, Parts = {
		{ "Block", V(1.2, 1.1, 1.4), V(0, -1.4, 0), C(255, 200, 40), M.Metal },
		{ "Cylinder", V(0.8, 2.2, 2.2), V(0, -0.5, -0.4), C(255, 200, 40), M.Metal, UP },
		{ "Cylinder", V(0.1, 1.5, 1.5), V(0, -0.07, -0.4), C(80, 200, 255), M.Neon, UP },
		{ "Block", V(2.2, 1.8, 0.8), V(0, 0.5, 1.1), C(255, 200, 40), M.Metal },
		{ "Block", V(2.4, 0.3, 1), V(0, 1.5, 1.1), C(255, 235, 150), M.Metal },
		{ "Ball", V(0.5, 0.5, 0.5), V(0.7, 1.8, 1.1), C(255, 50, 90), M.Neon } } },
	{ Id = "Crown", Name = "Stolen Crown", Rarity = "Legendary", Income = 340, Parts = {
		{ "Block", V(2.4, 0.9, 2.4), V(0, -0.3, 0), C(255, 200, 40), M.Metal },
		{ "Block", V(0.5, 1, 0.5), V(0.9, 0.6, 0.9), C(255, 200, 40), M.Metal },
		{ "Block", V(0.5, 1, 0.5), V(-0.9, 0.6, 0.9), C(255, 200, 40), M.Metal },
		{ "Block", V(0.5, 1, 0.5), V(0.9, 0.6, -0.9), C(255, 200, 40), M.Metal },
		{ "Block", V(0.5, 1, 0.5), V(-0.9, 0.6, -0.9), C(255, 200, 40), M.Metal },
		{ "Ball", V(0.8, 0.8, 0.8), V(0, -0.2, -1.2), C(255, 40, 80), M.Neon } } },
	{ Id = "Dino", Name = "Baby Dino", Rarity = "Legendary", Income = 400, Parts = {
		{ "Ball", V(2.2, 2.2, 2.2), V(0, -0.2, 0.3), C(80, 200, 105) },
		{ "Block", V(1.3, 1.1, 1.6), V(0, 1.3, -0.6), C(80, 200, 105) },
		{ "Block", V(0.6, 0.6, 1.8), V(0, -0.6, 1.8), C(60, 165, 85) },
		{ "Block", V(1.35, 0.2, 0.5), V(0, 1.6, -1), C(25, 25, 25) } } },

	-- Mythic
	{ Id = "Fridge", Name = "Fridge From the Future", Rarity = "Mythic", Income = 1_100, Parts = {
		{ "Block", V(2.2, 3.8, 1.8), V(0, 0, 0), C(225, 235, 245), M.Metal },
		{ "Block", V(2, 1.1, 0.2), V(0, 1.2, -0.9), C(60, 255, 215), M.Neon },
		{ "Block", V(2, 2.1, 0.2), V(0, -0.6, -0.9), C(195, 205, 220), M.Metal },
		{ "Block", V(0.2, 1.2, 0.3), V(-0.75, -0.4, -1.1), C(60, 65, 80), M.Metal },
		{ "Block", V(2.5, 0.25, 2.1), V(0, 0.55, 0), C(185, 90, 255), M.Neon },
		{ "Block", V(2.5, 0.25, 2.1), V(0, -1.75, 0), C(185, 90, 255), M.Neon } } },
	{ Id = "Moon", Name = "Piece of the Moon", Rarity = "Mythic", Income = 1_300, Parts = {
		{ "Ball", V(2.8, 2.8, 2.8), V(0, 0.2, 0), C(225, 230, 255), M.Neon },
		{ "Ball", V(0.9, 0.9, 0.9), V(0.7, 0.8, -0.9), C(150, 155, 185) },
		{ "Ball", V(0.7, 0.7, 0.7), V(-0.8, 0, -1), C(150, 155, 185) } } },
	{ Id = "Safe", Name = "A Smaller Safe", Rarity = "Mythic", Income = 1_600, Parts = {
		{ "Block", V(2.4, 2.4, 2.4), V(0, 0, 0), C(255, 65, 95), M.Metal },
		{ "Block", V(1.8, 1.8, 0.2), V(0, 0, -1.25), C(120, 20, 40), M.Metal },
		{ "Ball", V(0.6, 0.6, 0.6), V(0, 0, -1.4), C(255, 220, 90), M.Neon } } },

	-- Secret
	{ Id = "Teeth", Name = "Grandpa's Lost Teeth", Rarity = "Secret", Income = 6_000, Parts = {
		{ "Block", V(3, 0.7, 2), V(0, -1, 0), C(255, 110, 150) },
		{ "Block", V(2.7, 0.7, 0.5), V(0, -0.4, -0.75), C(255, 255, 255), M.Neon },
		{ "Block", V(3, 0.7, 2), V(0, 1.4, 0.3), C(255, 110, 150), M.SmoothPlastic, V(20, 0, 0) },
		{ "Block", V(2.7, 0.7, 0.5), V(0, 0.95, -0.6), C(255, 255, 255), M.Neon, V(20, 0, 0) },
		{ "Block", V(0.5, 2, 0.5), V(-1.2, 0.1, 0.8), C(255, 215, 90), M.Metal },
		{ "Block", V(0.5, 2, 0.5), V(1.2, 0.1, 0.8), C(255, 215, 90), M.Metal } } },
	{ Id = "Universe", Name = "Pocket Universe", Rarity = "Secret", Income = 8_000, Parts = {
		{ "Ball", V(3, 3, 3), V(0, 0.4, 0), C(40, 10, 80), M.Glass },
		{ "Ball", V(1.4, 1.4, 1.4), V(0, 0.4, 0), C(255, 120, 245), M.Neon },
		{ "Block", V(4.4, 0.15, 0.5), V(0, 0.4, 0), C(120, 240, 255), M.Neon },
		{ "Block", V(0.5, 0.15, 4.4), V(0, 0.4, 0), C(120, 240, 255), M.Neon } } },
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
