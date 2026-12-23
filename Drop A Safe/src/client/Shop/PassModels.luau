-- The 3D pictures on the pass cards: chunky letters with real things from the game, like the pass
-- icons (assets/store/scenes/pass_*.py). The icons have studs. Here the letters are only about 80
-- pixels high and not smoothed, so studs and stepped slopes turn into noise: keep them plain.
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Theme = require(script.Parent.Parent.UI.Theme)

local PassModels = {}
local BILL = Color3.fromRGB(70, 190, 95)
local BILL_DARK = Color3.fromRGB(40, 140, 70)
local LEAF = Color3.fromRGB(75, 205, 85)
local PAPER = Color3.fromRGB(240, 236, 215)

-- Each letter is 5 high and made of whole bars: { x, y, width, height, lean }. x and y are the
-- bar's middle from the letter's top left corner, and lean is in degrees, to the right.
local LETTERS = {
	["2"] = { Width = 3, { 1.5, 0.5, 3, 1 }, { 2.5, 1.5, 1, 3 }, { 1.5, 2.5, 3, 1 }, { 0.5, 3.5, 1, 3 }, { 1.5, 4.5, 3, 1 } },
	X = { Width = 4, { 2, 2.5, 1.1, 5.33, 35 }, { 2, 2.5, 1.1, 5.33, -35 } },
	V = { Width = 4, { 1.24, 2.5, 1.1, 4.9, -17 }, { 2.76, 2.5, 1.1, 4.9, 17 } },
	I = { Width = 1, { 0.5, 2.5, 1, 5 } },
	P = { Width = 3, { 0.5, 2.5, 1, 5 }, { 1.5, 0.5, 3, 1 }, { 2.5, 1.5, 1, 3 }, { 1.5, 2.5, 3, 1 } },
}

local function part(model, size, cframe, color, shape)
	local made = Theme.New("Part", { Parent = model, Anchored = true, Shape = shape or Enum.PartType.Block, Size = size, CFrame = cframe, Color = color, Material = Enum.Material.SmoothPlastic })
	model.PrimaryPart = model.PrimaryPart or made
	return made
end

-- Pictures turn a model by its pivot. Without this that is the first part, which may be tilted.
local function straight(model)
	model.PrimaryPart = nil
	model.WorldPivot = CFrame.new()
	return model
end

-- Writes words facing -Z, centred on `at`. A letter is 5 studs high before scale. The dark plate
-- behind each bar makes an outline, so the word stands out from what is behind it.
local function write(model, words, at, scale, color)
	local width = -1
	for letter in words:gmatch(".") do
		width += LETTERS[letter].Width + 1
	end
	local left = 0
	for letter in words:gmatch(".") do
		for _, bar in LETTERS[letter] do
			if type(bar) == "table" then
				-- Seen from the front, right is -X
				local place = at * CFrame.new((width / 2 - left - bar[1]) * scale, (2.5 - bar[2]) * scale, 0) * CFrame.Angles(0, 0, math.rad(bar[5] or 0))
				part(model, Vector3.new(bar[3], bar[4], 1.2) * scale, place, color)
				part(model, Vector3.new(bar[3] + 0.5, bar[4] + 0.5, 0.8) * scale, place * CFrame.new(0, 0, 0.6 * scale), Theme.Ink)
			end
		end
		left += LETTERS[letter].Width + 1
	end
end

function PassModels.Cash()
	local model = Instance.new("Model")
	for i, turn in { 30, -4, -34 } do -- notes bursting out of the top, each at its own depth or they flicker where they cross
		local bundle = CFrame.new((2 - i) * 1.9, 3.1 - math.abs(2 - i) * 0.6, (i - 2) * 0.25) * CFrame.Angles(0, 0, math.rad(-turn))
		part(model, Vector3.new(2.9, 0.9, 1.7), bundle, if i % 2 == 0 then BILL_DARK else BILL)
		part(model, Vector3.new(0.7, 1, 1.8), bundle, PAPER)
	end
	local safe = Models.Safe(Safes[3])
	safe:PivotTo(CFrame.Angles(0, math.rad(-14), 0))
	safe.Parent = model
	write(model, "2X", CFrame.new(0, -2.9, -3.4), 0.7, Theme.Gold)
	return straight(model)
end

-- Minutes of 2x cash, for the vault: a pile that grows with the box
function PassModels.Pile(bundles)
	local model = Instance.new("Model")
	local row, y, left = math.ceil((math.sqrt(8 * bundles + 1) - 1) / 2), 0, bundles
	while left > 0 do -- a triangle, widest at the bottom
		local count = math.min(row, left)
		for i = 1, count do
			local bundle = CFrame.new((i - (count + 1) / 2) * 3.2, y, 0) * CFrame.Angles(0, math.rad((i + y) % 2 * 14 - 7), 0)
			part(model, Vector3.new(3, 1.3, 1.8), bundle, if (i + row) % 2 == 0 then BILL_DARK else BILL)
			part(model, Vector3.new(0.8, 1.4, 1.9), bundle, PAPER)
		end
		left -= count
		row = math.max(row - 1, 1)
		y += 1.35
	end
	return straight(model)
end

function PassModels.Luck()
	local model = Instance.new("Model")
	part(model, Vector3.new(0.5, 3.6, 0.5), CFrame.new(0.9, -1.9, 1.4) * CFrame.Angles(0, 0, math.rad(-24)), BILL_DARK)
	for i = 0, 3 do
		-- Each leaf is two round lobes and a corner that meets the stem
		local leaf = CFrame.new(0, 1, 1.4) * CFrame.Angles(0, 0, math.rad(45 + i * 90))
		for _, side in { -1, 1 } do
			part(model, Vector3.new(0.7, 1.9, 1.9), leaf * CFrame.new(side * 0.68, 2.1, side * 0.03) * CFrame.Angles(0, math.rad(90), 0), LEAF, Enum.PartType.Cylinder)
		end
		part(model, Vector3.new(1.75, 1.75, 0.68), leaf * CFrame.new(0, 1.35, 0) * CFrame.Angles(0, 0, math.rad(45)), LEAF)
	end
	write(model, "2X", CFrame.new(0, -1.3, -0.8), 0.72, Theme.Gold)
	return straight(model)
end

function PassModels.Vip()
	local model = Instance.new("Model")
	write(model, "VIP", CFrame.new(), 1, Color3.fromRGB(255, 185, 35))
	local crown = Models.Loot(LootConfig.ById.Crown)
	crown:ScaleTo(1.5)
	crown:PivotTo(CFrame.new(0, 5.4, 0))
	crown.Parent = model
	return straight(model)
end

return PassModels
