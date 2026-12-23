-- The UPGRADES tab: one row per upgrade, and rebirth at the bottom.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Banner = require(script.Parent.Parent.UI.Banner)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local UpgradesPage = {}
local player = Players.LocalPlayer

-- What each row says at a level
local LINES = {
	Lift = function(level, maxed) return if maxed then "Top floor" else string.format("Floor %d > %d, more luck", level, level + 1) end,
	Strength = function(level, maxed) return if maxed then "Full speed" else "Haul safes faster" end,
	Slots = function(level, maxed) return if maxed then level .. " items" else string.format("%d > %d items", level, level + 1) end,
}

local function block(model, size, cframe, color, class)
	local part = Theme.New(class or "Part", { Parent = model, Anchored = true, Size = size, CFrame = cframe, Color = color, Material = Enum.Material.SmoothPlastic })
	model.PrimaryPart = model.PrimaryPart or part
	return part
end

-- The model beside each row
local PICTURES = {
	Lift = function()
		local model = Instance.new("Model")
		block(model, Vector3.new(5, 0.7, 5), CFrame.new(), Theme.Gold)
		block(model, Vector3.new(4.2, 0.3, 4.2), CFrame.new(0, 0.4, 0), Color3.fromRGB(60, 235, 255))
		block(model, Vector3.new(1.1, 2, 0.8), CFrame.new(0, 1.9, 0), Theme.Green)
		for _, side in { -1, 1 } do
			block(model, Vector3.new(0.8, 1.6, 1.5), CFrame.new(side * 0.75, 3.7, 0) * CFrame.Angles(0, -side * math.pi / 2, 0), Theme.Green, "WedgePart")
		end
		return model
	end,
	Strength = function()
		return Models.Safe(Safes[1])
	end,
	Slots = function()
		local model = Models.Loot(LootConfig.ById.Duck)
		block(model, Vector3.new(3.6, 1.8, 3.6), model.PrimaryPart.CFrame * CFrame.new(0, -2.7, 0), Color3.fromRGB(245, 245, 250))
		return model
	end,
}

-- A price you can pay is a solid button, one you can't is dull
local function priceLook(button, can, color)
	button.BackgroundColor3 = if can then color else Theme.Off
	button.TextColor3 = if can then Theme.Ink else Theme.Muted
end

function UpgradesPage.New(parent, board)
	local list = Theme.New("ScrollingFrame", {
		Name = "List", Parent = parent, BackgroundTransparency = 1, BorderSizePixel = 0, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y, ScrollBarThickness = 6, ScrollBarImageColor3 = Theme.Gold, Selectable = false,
	}, {
		Theme.New("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }),
	})

	local rows = {}
	local all = {}
	local function row(index, name, model, steps)
		local frame = Theme.New("Frame", { Name = name, Parent = list, LayoutOrder = index, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
		local picture = Showcase.New({ Name = "Picture", Parent = frame })
		Showcase.Set(picture, model)
		local label = Theme.Text({ Name = "Title", Parent = frame, FontFace = Theme.Font, Text = string.upper(name) })
		local line = Theme.Text({ Name = "Line", Parent = frame, TextColor3 = Theme.Muted })
		-- One square per level
		local pips = {}
		local pipRow = Theme.New("Frame", { Name = "Pips", Parent = frame, BackgroundTransparency = 1 }, {
			Theme.New("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 3), SortOrder = Enum.SortOrder.LayoutOrder }),
		})
		for i = 1, steps do
			pips[i] = Theme.New("Frame", { Parent = pipRow, LayoutOrder = i, BorderSizePixel = 0, BackgroundColor3 = Theme.Board, Size = UDim2.new(1 / steps, -3, 1, 0) })
		end
		local buy = Theme.Button({ Name = "Buy", Parent = frame, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -10, 0.5, 0) })
		local entry = { Frame = frame, Picture = picture, Title = label, Line = line, PipRow = pipRow, Pips = pips, Buy = buy, Scale = Theme.New("UIScale", { Parent = buy }) }
		table.insert(all, entry)
		return entry
	end
	for i, id in Upgrades.Order do
		rows[id] = row(i, Upgrades[id].Name, PICTURES[id](), Upgrades[id].Max)
		rows[id].Buy.Activated:Connect(function()
			Remotes.BuyUpgrade:FireServer(id)
		end)
	end
	-- Rebirth wipes progress, so it takes two presses
	local rebirth = row(#Upgrades.Order + 1, "Rebirth", Models.Safe(Safes[#Safes]), 0)
	local confirmUntil = 0

	local page = { Frame = list }

	function page.Layout(small)
		local height = if small then 56 else 88
		local left = height + 6
		local buyWidth = if small then 84 else 132
		for _, entry in all do
			entry.Frame.Size = UDim2.new(1, -10, 0, height)
			entry.Picture.Position, entry.Picture.Size = UDim2.fromOffset(4, 4), UDim2.fromOffset(height - 8, height - 8)
			entry.Title.Position, entry.Title.Size, entry.Title.TextSize = UDim2.fromOffset(left, if small then 3 else 7), UDim2.new(1, -left - buyWidth - 20, 0, if small then 20 else 32), if small then 20 else 32
			entry.Line.Position, entry.Line.Size, entry.Line.TextSize = UDim2.fromOffset(left, if small then 23 else 39), UDim2.new(1, -left - buyWidth - 20, 0, if small then 15 else 22), if small then 13 else 18
			entry.PipRow.Position, entry.PipRow.Size = UDim2.fromOffset(left, if small then 43 else 68), UDim2.new(1, -left - buyWidth - 24, 0, if small then 6 else 9)
			entry.Buy.Size, entry.Buy.TextSize = UDim2.fromOffset(buyWidth, if small then 38 else 56), if small then 21 else 36
		end
	end

	function page.First()
		return rows[Upgrades.Order[1]].Buy
	end

	local function refresh()
		local cash = player:GetAttribute("Cash") or 0
		local affordable = false
		for _, id in Upgrades.Order do
			local upgrade = Upgrades[id]
			local level = player:GetAttribute(id) or upgrade.Start
			local maxed = level >= upgrade.Max
			local cost = if maxed then 0 else upgrade.Cost(level)
			local can = not maxed and cash >= cost
			affordable = affordable or can
			rows[id].Line.Text = LINES[id](level, maxed)
			for i, pip in rows[id].Pips do
				pip.BackgroundColor3 = if i <= level then Theme.Gold else Theme.Board
			end
			rows[id].Buy.Text = if maxed then "MAX" else Format.Cash(cost)
			priceLook(rows[id].Buy, can, Theme.Green)
		end
		local cost = Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0)
		local confirming = os.clock() < confirmUntil
		rebirth.Line.Text = if confirming then "You lose everything else. Sure?" else string.format("Start over, +%d%% income forever", (Upgrades.Rebirth.IncomeBonus or 0.5) * 100)
		rebirth.Line.TextColor3 = if confirming then Theme.Red else Theme.Muted
		rebirth.Buy.Text = if confirming then "YES" else Format.Cash(cost)
		priceLook(rebirth.Buy, cash >= cost, if confirming then Theme.Red else Theme.Gold)
		board.SetBadge(affordable)
	end
	rebirth.Buy.Activated:Connect(function()
		if (player:GetAttribute("Cash") or 0) < Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0) then
			return
		end
		if os.clock() < confirmUntil then
			confirmUntil = 0
			Remotes.Rebirth:FireServer()
		else
			confirmUntil = os.clock() + 4
			task.delay(4.1, refresh)
		end
		refresh()
	end)

	player:GetAttributeChangedSignal("Cash"):Connect(refresh)
	for _, id in Upgrades.Order do
		local level = player:GetAttribute(id)
		player:GetAttributeChangedSignal(id):Connect(function()
			local before = level
			level = player:GetAttribute(id)
			if before and level and level > before then
				rows[id].Scale.Scale = 1.25
				TweenService:Create(rows[id].Scale, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Scale = 1 }):Play()
				Sounds.Cue("Upgrade")
			end
			refresh()
		end)
	end
	local rebirths = player:GetAttribute("Rebirths")
	player:GetAttributeChangedSignal("Rebirths"):Connect(function()
		local before = rebirths
		rebirths = player:GetAttribute("Rebirths")
		if before and rebirths and rebirths > before then
			board.Close()
			Banner.Vault("REBIRTH", 2, string.format("+%d%% income forever", rebirths * (Upgrades.Rebirth.IncomeBonus or 0.5) * 100))
			CameraFx.Fov(18)
			Sounds.Cue("Rebirth")
		end
		refresh()
	end)
	page.Refresh = refresh
	refresh()
	return page
end

return UpgradesPage
