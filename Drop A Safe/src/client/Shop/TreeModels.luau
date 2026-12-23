-- The 3D picture of every upgrade, by stat, and Hub for the middle of the tree. They have to read
-- at 40 pixels, both on navy and on the stat's own colour.
-- The first part of a model must not be rotated: the camera takes its front (-Z) from that one.
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Theme = require(script.Parent.Parent.UI.Theme)

local TreeModels = {}
local V = Vector3.new
local WHITE = Color3.fromRGB(245, 245, 250)
local CYAN = Color3.fromRGB(60, 235, 255)
local LEAF = Color3.fromRGB(45, 165, 70)
local BILL = Color3.fromRGB(40, 140, 70)
local BILL_DARK = Color3.fromRGB(28, 105, 55)
local PAPER = Color3.fromRGB(240, 236, 215)
local BLUE = Color3.fromRGB(50, 110, 225)
local FACING = CFrame.Angles(0, math.pi / 2, 0) -- turns a Cylinder's round side to the front

local function part(model, size, place, color, shape)
	local made = Theme.New(if shape == "Wedge" then "WedgePart" else "Part", {
		Parent = model, Anchored = true, Size = size, CFrame = if typeof(place) == "Vector3" then CFrame.new(place) else place, Color = color, Material = Enum.Material.SmoothPlastic,
	})
	if shape and shape ~= "Wedge" then
		made.Shape = Enum.PartType[shape]
	end
	model.PrimaryPart = model.PrimaryPart or made
	return made
end

-- Two wedges back to back: an arrowhead, or a roof. at is its middle.
local function peak(model, at, width, height, depth, color)
	for _, side in { -1, 1 } do
		part(model, V(depth, height, width / 2), CFrame.new(at + V(side * width / 4, 0, 0)) * CFrame.Angles(0, -side * math.pi / 2, 0), color, "Wedge")
	end
end

function TreeModels.Hub()
	return Models.Safe(Safes[1])
end

function TreeModels.Lift()
	local model = Instance.new("Model")
	part(model, V(5, 0.7, 5), V(0, 0, 0), Theme.Gold)
	part(model, V(4.2, 0.3, 4.2), V(0, 0.4, 0), CYAN)
	part(model, V(1.1, 2, 0.8), V(0, 1.9, 0), Theme.Green)
	peak(model, V(0, 3.7, 0), 3, 1.6, 0.8, Theme.Green)
	return model
end

-- A barbell. A safe would look just like the middle of the tree
function TreeModels.Strength()
	local model = Instance.new("Model")
	part(model, V(6, 0.45, 0.45), V(0, 0, 0), Theme.SteelLight)
	for _, side in { -1, 1 } do
		part(model, V(0.7, 3.2, 3.2), V(side * 1.7, 0, 0), WHITE, "Cylinder")
		part(model, V(0.6, 2.3, 2.3), V(side * 2.4, 0, 0), Theme.Gold, "Cylinder")
	end
	return model
end

-- An item on a pedestal
function TreeModels.Slots()
	local model = Models.Loot(LootConfig.ById.Duck)
	part(model, V(3.6, 1.8, 3.6), model.PrimaryPart.CFrame * CFrame.new(0, -2.7, 0), WHITE)
	return model
end

-- Two bundles of cash and a coin
function TreeModels.Payday()
	local model = Instance.new("Model")
	part(model, V(4.2, 1.2, 2.2), V(0, -0.7, 0), BILL_DARK)
	part(model, V(1, 1.3, 2.3), V(0, -0.7, 0), PAPER)
	local top = CFrame.new(0.2, 0.55, 0.1) * CFrame.Angles(0, math.rad(10), 0)
	part(model, V(4.2, 1.2, 2.2), top, BILL)
	part(model, V(1, 1.3, 2.3), top, PAPER)
	part(model, V(0.4, 2.1, 2.1), CFrame.new(-1.3, -0.25, -1.5) * FACING, Theme.Gold, "Cylinder")
	return model
end

-- A four-leaf clover
function TreeModels.Luck()
	local model = Instance.new("Model")
	part(model, V(0.7, 0.7, 0.8), V(0, 0, 0), BILL)
	part(model, V(0.5, 3, 0.5), CFrame.new(0.7, -2, 0.3) * CFrame.Angles(0, 0, math.rad(20)), BILL)
	for i = 0, 3 do
		-- Each leaf is two round lobes and a corner that meets the stem
		local leaf = CFrame.Angles(0, 0, math.rad(45 + i * 90))
		for _, side in { -1, 1 } do
			part(model, V(0.7, 1.9, 1.9), leaf * CFrame.new(side * 0.68, 2.1, 0) * FACING, LEAF, "Cylinder")
		end
		part(model, V(1.75, 1.75, 0.68), leaf * CFrame.new(0, 1.35, 0) * CFrame.Angles(0, 0, math.rad(45)), LEAF)
	end
	return model
end

-- A sneaker, from the side
function TreeModels.Shoes()
	local model = Instance.new("Model")
	part(model, V(4.4, 0.5, 1.8), V(0, -1, 0), WHITE)
	part(model, V(3.6, 0.9, 1.6), V(-0.2, -0.3, 0), BLUE)
	part(model, V(0.8, 0.9, 1.65), V(1.8, -0.3, 0), WHITE)
	part(model, V(1.7, 1.4, 1.6), V(-1.15, 0.85, 0), BLUE)
	part(model, V(1.8, 0.35, 1.7), V(-1.15, 1.6, 0), WHITE)
	part(model, V(1.55, 1.2, 1.6), CFrame.new(0.5, 0.75, 0) * CFrame.Angles(0, -math.pi / 2, 0), BLUE, "Wedge")
	part(model, V(0.35, 0.95, 1.7), V(0.1, -0.3, 0), Theme.Gold)
	return model
end

-- A lightning bolt with a dark edge, so it shows on orange
function TreeModels.Stamina()
	local model = Instance.new("Model")
	for _, layer in { { 0.6, 0.35, Theme.Ink }, { 0, 0, Color3.fromRGB(255, 235, 80) } } do
		local extra, back, color = layer[1], layer[2], layer[3]
		local tilt = CFrame.Angles(0, 0, math.rad(25))
		part(model, V(2.6 + extra, 0.9 + extra, 0.8), V(0, 0, back), color)
		part(model, V(1.4 + extra, 2.8 + extra, 0.8), CFrame.new(-0.6, 1.2, back) * tilt, color)
		part(model, V(1 + extra, 2.8 + extra, 0.8), CFrame.new(0.6, -1.3, back) * tilt, color)
	end
	return model
end

-- The lift again, with two arrows and no stops
function TreeModels.Express()
	local model = Instance.new("Model")
	part(model, V(4.6, 0.7, 3), V(0, 0, 0), Theme.Gold)
	peak(model, V(0, 1.5, 0), 4, 1.6, 0.9, WHITE)
	peak(model, V(0, 3.4, 0), 4, 1.6, 0.9, WHITE)
	return model
end

-- Twins
function TreeModels.Twin()
	local model = Instance.new("Model")
	for _, side in { -1, 1 } do
		local gnome = Models.Loot(LootConfig.ById.Gnome)
		gnome:PivotTo(CFrame.new(side * 1.1, 0, 0))
		gnome.Parent = model
		model.PrimaryPart = model.PrimaryPart or gnome.PrimaryPart
	end
	return model
end

-- A cloud blowing
function TreeModels.SecondWind()
	local model = Instance.new("Model")
	part(model, V(2.6, 1.2, 1.4), V(1, -0.5, 0), WHITE)
	part(model, V(2.6, 2.6, 2.6), V(1, 0.4, 0), WHITE, "Ball")
	part(model, V(1.9, 1.9, 1.9), V(2.3, -0.15, 0), WHITE, "Ball")
	part(model, V(1.9, 1.9, 1.9), V(-0.3, -0.15, 0), WHITE, "Ball")
	for i, length in { 1.6, 2.4, 1.6 } do
		part(model, V(length, 0.4, 0.4), V(-1.5 - length / 2, 1.6 - i * 0.8, 0), CYAN)
	end
	return model
end

-- A house
function TreeModels.Zip()
	local model = Instance.new("Model")
	part(model, V(3.4, 2.4, 2.8), V(0, 0, 0), PAPER)
	part(model, V(1, 1.6, 0.2), V(0, -0.4, -1.45), BLUE)
	part(model, V(0.7, 1.6, 0.7), V(-1.2, 2.3, 0.5), Theme.SteelLight)
	peak(model, V(0, 2, 0), 4.4, 1.7, 3.2, Theme.Red)
	return model
end

return TreeModels
