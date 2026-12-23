-- The bar under the upgrade tree: what the selected hexagon does, and the button that buys it.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)
local Format = require(Shared.Util.Format)
local Stats = require(Shared.Util.Stats)
local Layout = require(script.Parent.Parent.UI.Layout)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Sign = require(script.Parent.Parent.UI.Sign)
local Theme = require(script.Parent.Parent.UI.Theme)
local TreeModels = require(script.Parent.TreeModels)

local TreeBar = {}
local player = Players.LocalPlayer

-- Stands in for the player at another level of one stat, so Util/Stats can do the sums
local function at(stat, level)
	return {
		GetAttribute = function(_, name)
			return if name == stat then level else player:GetAttribute(name)
		end,
	}
end

local function percent(share)
	return math.round(share * 100) .. "%"
end

local function bonus(stat)
	return function(level)
		return "+" .. percent(level * Upgrades[stat].Each)
	end
end

-- { words before, number at a level, words after, words after only while there is a next level }
local LEVELS = {
	Lift = { "Floor ", tostring, "", ", more luck" },
	Strength = { "Haul safes at ", function(level)
		-- As a share of walking speed, like Stats.Speed does it
		return percent(Game.SafeSpeedMin + (Game.SafeSpeedMax - Game.SafeSpeedMin) * Stats.HaulShare(at("Strength", level)))
	end, " speed", "" },
	Slots = { "Pedestals ", tostring, "", "" },
	Payday = { "Income ", bonus("Payday"), "", "" },
	Luck = { "Luck ", bonus("Luck"), ", every safe", "" },
	Shoes = { "Speed ", bonus("Shoes"), "", "" },
	Stamina = { "Sprint ", function(level)
		return string.format("%gs", Stats.StaminaSeconds(at("Stamina", level)))
	end, "", "" },
}

local ABILITIES = {
	Express = function()
		return "Straight to your best floor"
	end,
	Twin = function()
		return percent(Upgrades.Twin.Chance) .. " chance of a second item"
	end,
	SecondWind = function()
		return "Dropping a safe refills stamina"
	end,
	Zip = function()
		local key = Layout.Key("R", nil)
		return (if key then "Press " .. key .. ": home" else "Home") .. " with your loot, every " .. Upgrades.Zip.Cooldown .. "s"
	end,
}

local function words(node, state, level)
	if ABILITIES[node.Stat] then
		return ABILITIES[node.Stat]()
	end
	local line = LEVELS[node.Stat]
	if state == "Owned" then
		return line[1] .. line[2](node.To) .. line[3]
	end
	return line[1] .. line[2](level) .. " > " .. line[2](level + 1) .. line[3] .. line[4]
end

function TreeBar.New(parent)
	local frame = Sign.Board({ Name = "Bar", Parent = parent, BackgroundColor3 = Theme.Inset, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 2, 1, -2) }, 2)
	local picture = Showcase.New({ Name = "Picture", Parent = frame })
	local question = Theme.Text({ Name = "Question", Parent = frame, FontFace = Theme.Font, Text = "?", TextColor3 = Theme.Muted, TextXAlignment = Enum.TextXAlignment.Center })
	local title = Theme.Text({ Name = "Title", Parent = frame, FontFace = Theme.Font })
	local line = Theme.Text({ Name = "Line", Parent = frame, TextTruncate = Enum.TextTruncate.AtEnd })
	local buy = Theme.Button({ Name = "Buy", Parent = frame, AnchorPoint = Vector2.new(1, 0.5) })
	-- A gamepad buys straight from the hexagon it is on
	local key = Theme.KeyCap({ Parent = buy, Text = "A", Visible = false, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 6, 0, 2), Size = UDim2.fromOffset(24, 24), Rotation = 6 })
	local bar = { Buy = buy }
	local open = false
	local model -- which picture is up

	function bar.Afford(can)
		local lit = open and can
		buy.BackgroundColor3 = if lit then Theme.Green else Theme.Off
		buy.TextColor3 = if lit then Theme.Ink else Theme.Muted
	end

	-- node is nil for the safe in the middle
	function bar.Show(node, state, level, cost, can)
		open = state == "Open"
		local known = open or state == "Owned"
		local wanted = if node then node.Stat else "Hub"
		if known and model ~= wanted then
			model = wanted
			Showcase.Set(picture, TreeModels[wanted]())
		end
		picture.Visible, question.Visible = known, not known
		if not known then
			title.Text, title.TextColor3, line.Text = "???", Theme.Muted, "Buy the one before it"
		elseif node then
			title.Text, title.TextColor3, line.Text = string.upper(node.Name), Upgrades[node.Stat].Color, words(node, state, level)
		else
			title.Text, title.TextColor3, line.Text = "YOUR SAFE", Theme.White, "Everything starts here"
		end
		buy.Text = if open then "BUY " .. Format.Cash(cost) elseif known then "OWNED" else "LOCKED"
		buy.AutoButtonColor = open
		key.Visible = open and Layout.Gamepad
		bar.Afford(can)
	end

	-- Returns its height
	function bar.Layout(small)
		local height, buyWidth = if small then 52 else 92, if small then 118 else 210
		local left = height + (if small then 4 else 10)
		local wide = UDim2.new(1, -left - buyWidth - 20, 0, 0)
		frame.Size = UDim2.new(1, -4, 0, height)
		for _, object in { picture, question } do
			object.Position, object.Size = UDim2.fromOffset(5, 3), UDim2.fromOffset(height - 6, height - 6)
		end
		question.TextSize = if small then 36 else 64
		title.Position, title.Size, title.TextSize = UDim2.fromOffset(left, if small then 4 else 9), wide + UDim2.fromOffset(0, if small then 24 else 42), if small then 23 else 40
		line.Position, line.Size, line.TextSize = UDim2.fromOffset(left, if small then 29 else 54), wide + UDim2.fromOffset(0, if small then 17 else 26), if small then 13 else 21
		buy.Position, buy.Size, buy.TextSize = UDim2.new(1, if small then -6 else -12, 0.5, 0), UDim2.fromOffset(buyWidth, height - (if small then 12 else 24)), if small then 22 else 38
		return height + 4
	end

	return bar
end

return TreeBar
