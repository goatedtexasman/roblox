--[[
	The chance of every item, with and without the 2x Luck pass, and the button that buys it.
	Also what the free daily safe of Roblox Plus members can hold.
	Roblox requires this before luck can be sold: every outcome, as a percentage, for every case
	that changes it, and always up to date. So it covers each safe, floor and Lucky Minute.
]]
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Passes)
local Game = require(Shared.Config.Game)
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Tower = require(Shared.Config.Tower)
local Luck = require(Shared.Util.Luck)
local Passes = require(Shared.Util.Passes)
local Stats = require(Shared.Util.Stats)
local Upgrades = require(Shared.Config.Upgrades)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local PassPrice = require(script.Parent.PassPrice)

local OddsPage = {}
local player = Players.LocalPlayer
local PASS = Config.Luck

-- Roblox asks for four places after the first digit that is not zero
local function percent(chance)
	local value = chance * 100
	if value <= 0 then
		return "0%"
	elseif chance >= 1 then
		return "100%"
	end
	return string.format("%." .. math.max(0, 4 - math.floor(math.log10(value))) .. "f%%", value)
end

function OddsPage.New(parent)
	local frame = Theme.New("Frame", { Name = "Odds", Parent = parent, Visible = false, BackgroundTransparency = 1 })
	local picks = Theme.New("Frame", { Name = "Picks", Parent = frame, BackgroundTransparency = 1 }, {
		Theme.New("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local heads = Theme.New("Frame", { Name = "Heads", Parent = frame, BackgroundTransparency = 1 })
	local list = Theme.New("ScrollingFrame", {
		Name = "List", Parent = frame, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y, ScrollBarThickness = 6, ScrollBarImageColor3 = Theme.Gold,
	}, { Theme.New("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder }) })
	local buy = Theme.Button({ Name = "Buy", Parent = frame, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1) })

	local rows = {} -- { Frame, Name, Now, With }
	local function row(target, order, name, color, font)
		local line = Theme.New("Frame", { Name = name, Parent = target, LayoutOrder = order, BackgroundTransparency = 1 })
		local entry = { Frame = line, Big = font == Theme.Font }
		for key, props in {
			Name = { Position = UDim2.fromOffset(10, 0), Size = UDim2.new(0.44, -10, 1, 0), Text = name },
			Now = { Position = UDim2.fromScale(0.44, 0), Size = UDim2.fromScale(0.26, 1), TextXAlignment = Enum.TextXAlignment.Right },
			With = { Position = UDim2.fromScale(0.7, 0), Size = UDim2.new(0.3, -14, 1, 0), TextXAlignment = Enum.TextXAlignment.Right },
		} do
			props.Name, props.Parent, props.FontFace, props.TextColor3 = key, line, font, color
			entry[key] = Theme.Text(props)
		end
		table.insert(rows, entry)
		return entry
	end
	local head = row(heads, 0, "LOOT", Theme.Muted, Theme.Font)
	local rarityRows, itemRows = {}, {}
	local order = 0
	for _, rarity in LootConfig.Rarities do
		order += 1
		rarityRows[rarity.Id] = row(list, order, string.upper(rarity.Id), rarity.Color, Theme.Font)
		for _, item in LootConfig.ByRarity[rarity.Id] do
			order += 1
			itemRows[item] = row(list, order, item.Name, Theme.White, Theme.Body)
		end
	end
	local note = Theme.Text({
		Name = "Note", Parent = list, LayoutOrder = order + 1, TextColor3 = Theme.Muted, TextWrapped = true, AutomaticSize = Enum.AutomaticSize.Y, Size = UDim2.new(1, -10, 0, 0),
		Text = string.format(
			"The pass gives %gx luck on every safe you drop, for good. Odds include your own Luck upgrades and are for a drop to the ground from the floor's edge; a lower fall is less lucky. Lucky Minute gives everyone %gx for %d seconds, %d seconds after the last one. Airdrops ignore the pass. The free daily safe for Roblox Plus members is the best one you could buy when you claim it, at least a %s, with these same odds. Double Drop has a %g%% chance of a second item, with these same odds. Probabilities are rounded and may not sum to exactly 100%%.",
			PASS.Multiplier, Game.LuckyMultiplier, Game.LuckySeconds, Game.LuckyEvery, Safes[2].Name, Upgrades.Twin.Chance * 100
		),
	})
	Theme.New("UIPadding", { Parent = note, PaddingLeft = UDim.new(0, 10), PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) })

	local safe, floor, lucky = 1, 1, false
	local page = { Frame = frame, First = function() return buy end }

	local pickButtons = {}
	local function pick(index, width, onPress)
		local button = Theme.New("TextButton", {
			Name = "Pick" .. index, Parent = picks, LayoutOrder = index, FontFace = Theme.Font, TextColor3 = Theme.White, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0, Size = UDim2.new(width, -4, 1, 0),
		}, { Theme.Corner() })
		button.Activated:Connect(function()
			onPress()
			page.Draw()
		end)
		pickButtons[index] = button
	end
	pick(1, 0.36, function() safe = safe % #Safes + 1 end)
	pick(2, 0.24, function() floor = floor % #Tower.Heights + 1 end)
	pick(3, 0.4, function() lucky = not lucky end)

	local function draw()
		if not frame.Visible then
			return
		end
		local owned = Passes.Has(player, "Luck")
		pickButtons[1].Text = string.upper(Safes[safe].Name) .. "  >"
		pickButtons[2].Text = "FLOOR " .. floor .. "  >"
		pickButtons[3].Text = if lucky then "LUCKY MINUTE: ON" else "LUCKY MINUTE: OFF"
		pickButtons[3].TextColor3 = if lucky then Theme.Gold else Theme.White
		-- For someone who has the pass, "with" is what they get now
		head.Now.Text = "WITHOUT"
		head.With.Text = if owned then "YOU, 2X LUCK" else "WITH 2X LUCK"
		local luck = Stats.SafeLuck(player, Safes[safe].Luck, { NoPass = true }) * Luck.ForFall(Tower.Heights[floor]) * (if lucky then Game.LuckyMultiplier else 1)
		local now, with = Luck.Chances(luck), Luck.Chances(luck * PASS.Multiplier)
		for _, rarity in LootConfig.Rarities do
			local entry = rarityRows[rarity.Id]
			entry.Now.Text, entry.With.Text = percent(now[rarity.Id]), percent(with[rarity.Id])
			local pool = LootConfig.ByRarity[rarity.Id]
			for _, item in pool do
				itemRows[item].Now.Text, itemRows[item].With.Text = percent(now[rarity.Id] / #pool), percent(with[rarity.Id] / #pool)
			end
		end
		buy.Visible = Passes.State(player, "Luck") ~= nil -- not for sale yet
		buy.BackgroundColor3 = if owned then Theme.Off else Theme.Green
		buy.TextColor3 = if owned then Theme.Muted else Theme.Ink
		if owned then
			buy.Text = "YOURS"
		else
			task.spawn(function()
				local price = PassPrice.Text("Luck")
				if not Passes.Has(player, "Luck") then
					buy.Text = "2X LUCK  " .. price
				end
			end)
		end
	end

	page.Draw = draw

	-- Starts on what the player would drop right now
	function page.Refresh()
		local cash = player:GetAttribute("Cash") or 0
		safe = 1
		for i, tier in Safes do
			if cash >= tier.Cost or tier.Id == player:GetAttribute("CarryId") then
				safe = i
			end
		end
		floor = player:GetAttribute("Lift") or 1
		lucky = Luck.Boosts(nil) > 1
		list.CanvasPosition = Vector2.zero
		draw()
	end

	function page.Layout(small)
		local pickHeight, headHeight, buyHeight = if small then 28 else 38, if small then 18 else 26, if small then 34 else 50
		picks.Size = UDim2.new(1, -10, 0, pickHeight)
		for _, button in pickButtons do
			button.TextSize = if small then 15 else 21
		end
		heads.Position, heads.Size = UDim2.fromOffset(0, pickHeight + 4), UDim2.new(1, -10, 0, headHeight)
		list.Position, list.Size = UDim2.fromOffset(0, pickHeight + headHeight + 6), UDim2.new(1, -10, 1, -pickHeight - headHeight - buyHeight - 14)
		buy.Size, buy.TextSize = UDim2.new(0.6, 0, 0, buyHeight), if small then 21 else 30
		note.TextSize = if small then 12 else 15
		for _, entry in rows do
			entry.Frame.Size = if entry == head then UDim2.fromScale(1, 1) else UDim2.new(1, 0, 0, if small then (if entry.Big then 22 else 17) else (if entry.Big then 32 else 23))
			for _, key in { "Name", "Now", "With" } do
				entry[key].TextSize = if small then (if entry.Big then 16 else 13) else (if entry.Big then 23 else 17)
			end
		end
	end

	buy.Activated:Connect(function()
		Remotes.BuyPass:FireServer("Luck")
	end)
	player:GetAttributeChangedSignal(Passes.Attribute("Luck")):Connect(draw)
	player:GetAttributeChangedSignal("Luck"):Connect(draw)
	workspace:GetAttributeChangedSignal("LuckMultiplier"):Connect(function()
		lucky = Luck.Boosts(nil) > 1
		draw()
	end)
	return page
end

return OddsPage
