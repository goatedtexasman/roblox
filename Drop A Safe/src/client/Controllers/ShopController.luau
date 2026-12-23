-- The shop board and the button that opens it. Two tabs: UPGRADES (here) and PASSES (Shop/PassPage,
-- with the odds in Shop/OddsPage).
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Banner = require(script.Parent.Parent.UI.Banner)
local Sign = require(script.Parent.Parent.UI.Sign)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local PassPage = require(script.Parent.Parent.Shop.PassPage)
local OddsPage = require(script.Parent.Parent.Shop.OddsPage)

local ShopController = {}
local player = Players.LocalPlayer
local panel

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

function ShopController.IsOpen()
	return panel ~= nil and panel.Visible
end

function ShopController.Start()
	local screen = Theme.Screen("Shop", 5)
	local open = Theme.Button({ Name = "Open", Parent = screen, Text = "UPGRADES", BackgroundColor3 = Theme.Gold })
	local openKey = Theme.KeyCap({ Parent = open, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 8, 0, 2), Size = UDim2.fromOffset(26, 26), Rotation = 6 })
	-- Shows up when something is affordable
	local badge = Theme.New("Frame", {
		Name = "Badge", Parent = screen, Visible = false, BackgroundColor3 = Theme.Green, AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(18, 18), ZIndex = 3,
	}, { Theme.Corner(9), Theme.Stroke(2.5, Theme.Ink, true) })

	-- Built like the GRAB A SAFE sign over the yard
	panel = Sign.Board({ Name = "Panel", Parent = screen, Visible = false, Active = true, ZIndex = 5 }, 5)
	Theme.New("UISizeConstraint", { Parent = panel, MaxSize = Vector2.new(580, 486) })
	local panelScale = Theme.New("UIScale", { Parent = panel })
	local awning = Sign.Awning({ Name = "Awning", Parent = panel }, 16)
	local chase = Sign.Bulbs({ Name = "Bulbs", Parent = panel, ZIndex = 4, AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.new(1, 0, 0, 14) }, 17, 11)
	chase()
	-- The tabs are the board's heading: the open one is gold
	local tabRow = Theme.New("Frame", { Name = "Tabs", Parent = panel, BackgroundTransparency = 1 }, {
		Theme.New("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local tabs = {}
	for i, name in { "UPGRADES", "PASSES" } do
		tabs[i] = Theme.New("TextButton", { Name = name, Parent = tabRow, LayoutOrder = i, Text = name, FontFace = Theme.Font, BackgroundTransparency = 1, AutomaticSize = Enum.AutomaticSize.X, Size = UDim2.fromScale(0, 1) }, {
			Theme.New("UIPadding", { PaddingRight = UDim.new(0, 22) }),
		})
	end
	local close = Theme.New("TextButton", {
		Name = "Close", Parent = panel, Text = "X", FontFace = Theme.Font, TextColor3 = Theme.Gold, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, AnchorPoint = Vector2.new(1, 0),
	}, { Theme.Corner(), Theme.Stroke(2, Theme.Gold, true) })
	local list = Theme.New("ScrollingFrame", {
		Name = "List", Parent = panel, BackgroundTransparency = 1, BorderSizePixel = 0, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y, ScrollBarThickness = 6, ScrollBarImageColor3 = Theme.Gold, Selectable = false,
	}, {
		Theme.New("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }),
	})

	local show
	local odds = OddsPage.New(panel)
	local passes = PassPage.New(panel, function()
		show(odds)
	end)
	local upgradesPage = { Frame = list }
	-- Turns the board to one page
	function show(page)
		for _, other in { upgradesPage, passes, odds } do
			other.Frame.Visible = other == page
		end
		tabs[1].TextColor3 = if page == upgradesPage then Theme.Gold else Theme.Off
		tabs[2].TextColor3 = if page == upgradesPage then Theme.Off else Theme.Gold
		tabs[2].Visible = PassPage.AnyPasses()
		if page == odds then
			odds.Open()
		elseif page == passes then
			passes.Refresh()
		end
		if Layout.Gamepad and panel.Visible then
			GuiService.SelectedObject = page.First()
		end
	end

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
	function upgradesPage.First()
		return rows[Upgrades.Order[1]].Buy
	end
	for i, page in { upgradesPage, passes } do
		tabs[i].Activated:Connect(function()
			if not page.Frame.Visible then
				show(page)
				Sounds.Cue("Open")
			end
		end)
	end
	-- Rebirth wipes progress, so it takes two presses
	local rebirth = row(#Upgrades.Order + 1, "Rebirth", Models.Safe(Safes[#Safes]), 0)
	local confirmUntil = 0

	Layout.Bind(function()
		local small = Layout.Small
		local key = Layout.Key("G", "Y")
		openKey.Visible, openKey.Text = key ~= nil, key or ""
		open.TextSize = if small then 21 else 32
		if small then
			open.AnchorPoint, open.Position, open.Size = Vector2.new(1, 0), UDim2.new(1, -12, 0, 6), UDim2.fromOffset(126, 38)
			badge.Position = UDim2.new(1, -136, 0, 8)
			-- Between the thumbs, and above the hotbar
			panel.AnchorPoint, panel.Position, panel.Size = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 8), UDim2.new(0.64, 0, 1, -78)
			awning.Position, awning.Size = UDim2.new(), UDim2.new(1, 0, 0, 14)
			tabRow.Position, tabRow.Size = UDim2.fromOffset(12, 17), UDim2.new(1, -70, 0, 28)
			close.Position, close.Size, close.TextSize = UDim2.new(1, -8, 0, 18), UDim2.fromOffset(40, 27), 18
			list.Position, list.Size = UDim2.fromOffset(8, 50), UDim2.new(1, -14, 1, -56)
		else
			if Layout.Touch then
				open.AnchorPoint, open.Position = Vector2.new(1, 0), UDim2.new(1, -16, 0.45, 0)
				badge.Position = UDim2.new(1, -164, 0.45, 2)
			else
				open.AnchorPoint, open.Position = Vector2.new(0, 0.5), UDim2.new(0, 18, 0.5, 0)
				badge.Position = UDim2.new(0, 18, 0.5, -25)
			end
			open.Size = UDim2.fromOffset(150, 52)
			panel.AnchorPoint, panel.Position, panel.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.new(0.92, 0, 0.86, 0)
			awning.Position, awning.Size = UDim2.new(), UDim2.new(1, 0, 0, 30)
			tabRow.Position, tabRow.Size = UDim2.fromOffset(18, 34), UDim2.new(1, -90, 0, 52)
			close.Position, close.Size, close.TextSize = UDim2.new(1, -14, 0, 42), UDim2.fromOffset(40, 38), 24
			list.Position, list.Size = UDim2.fromOffset(14, 92), UDim2.new(1, -22, 1, -104)
		end
		for _, tab in tabs do
			tab.TextSize = if small then 24 else 48
		end
		for _, page in { passes, odds } do
			page.Frame.Position, page.Frame.Size = list.Position, list.Size
			page.Layout(small)
		end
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
	end)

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
		badge.Visible = affordable and not panel.Visible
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
			panel.Visible = false
			Banner.Vault("REBIRTH", 2, string.format("+%d%% income forever", rebirths * (Upgrades.Rebirth.IncomeBonus or 0.5) * 100))
			CameraFx.Fov(18)
			Sounds.Cue("Rebirth")
		end
		refresh()
	end)
	panel:GetPropertyChangedSignal("Visible"):Connect(refresh)
	refresh()

	local function toggle()
		panel.Visible = not panel.Visible
		Sounds.Cue(if panel.Visible then "Open" else "Close")
		if panel.Visible then
			panelScale.Scale = 0.92
			TweenService:Create(panelScale, TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1 }):Play()
			task.spawn(function()
				while panel.Visible do
					chase()
					task.wait(0.45)
				end
			end)
			show(upgradesPage)
		end
	end
	panel:GetPropertyChangedSignal("Visible"):Connect(function()
		local selected = GuiService.SelectedObject
		if not panel.Visible and selected and selected:IsDescendantOf(panel) then
			GuiService.SelectedObject = nil
		end
	end)
	open.Activated:Connect(toggle)
	close.Activated:Connect(toggle)
	UserInputService.InputBegan:Connect(function(input, handled)
		-- With a button selected the gamepad may count as handled, but these must still work
		if input.KeyCode == Enum.KeyCode.ButtonY or (input.KeyCode == Enum.KeyCode.G and not handled) then
			toggle()
		elseif input.KeyCode == Enum.KeyCode.ButtonB and panel.Visible then
			-- After every other listener, so DropController still sees the panel open
			task.defer(function()
				panel.Visible = false
			end)
		end
	end)
end

return ShopController
