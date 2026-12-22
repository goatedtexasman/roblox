-- The Upgrades panel and the button that opens it.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Banner = require(script.Parent.Parent.UI.Banner)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local ShopController = {}
local player = Players.LocalPlayer
local panel

function ShopController.IsOpen()
	return panel ~= nil and panel.Visible
end

function ShopController.Start()
	local screen = Theme.Screen("Shop", 5)
	local open = Theme.Button({ Name = "Open", Parent = screen, Text = "Upgrades", BackgroundColor3 = Theme.Blue })
	-- Shows up when something is affordable
	local badge = Theme.New("Frame", {
		Name = "Badge", Parent = screen, Visible = false, BackgroundColor3 = Theme.Green, AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(20, 20), ZIndex = 3,
	}, { Theme.Corner(10), Theme.Stroke(2.5, Theme.Dark, true) })

	panel = Theme.New("Frame", {
		Name = "Panel", Parent = screen, Visible = false, Active = true, BackgroundColor3 = Theme.Panel, ZIndex = 5,
	}, {
		Theme.Corner(20), Theme.Stroke(4, Theme.Dark, true),
		Theme.New("UISizeConstraint", { MaxSize = Vector2.new(560, 430) }),
	})
	local panelScale = Theme.New("UIScale", { Parent = panel })
	local title = Theme.Label({ Parent = panel, Text = "UPGRADES", TextXAlignment = Enum.TextXAlignment.Left })
	local close = Theme.Button({ Name = "Close", Parent = panel, Text = "X", BackgroundColor3 = Theme.Red, AnchorPoint = Vector2.new(1, 0) })
	local list = Theme.New("ScrollingFrame", {
		Name = "List", Parent = panel, BackgroundTransparency = 1, BorderSizePixel = 0, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y, ScrollBarThickness = 6, ScrollBarImageColor3 = Theme.Grey, Selectable = false,
	}, {
		Theme.New("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }),
		-- Room for the button outlines, which would be cut off at the edge
		Theme.New("UIPadding", { PaddingTop = UDim.new(0, 3), PaddingBottom = UDim.new(0, 6) }),
	})

	local rows = {}
	local frames = {}
	local function row(index, name, blurb)
		local frame = Theme.New("Frame", { Name = name, Parent = list, LayoutOrder = index, BackgroundColor3 = Theme.Dark }, { Theme.Corner(12) })
		local label = Theme.Label({ Parent = frame, Text = name, Position = UDim2.fromScale(0.03, 0.08), Size = UDim2.fromScale(0.6, 0.46), TextXAlignment = Enum.TextXAlignment.Left })
		Theme.Label({ Parent = frame, Text = blurb, TextColor3 = Color3.fromRGB(190, 195, 215), Position = UDim2.fromScale(0.03, 0.57), Size = UDim2.fromScale(0.62, 0.34), TextXAlignment = Enum.TextXAlignment.Left })
		local buy = Theme.Button({ Name = "Buy", Parent = frame, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(0.98, 0.5), Size = UDim2.fromScale(0.3, 0.76) })
		local scale = Theme.New("UIScale", { Parent = buy })
		table.insert(frames, frame)
		return { Name = label, Buy = buy, Scale = scale }
	end
	for i, id in Upgrades.Order do
		rows[id] = row(i, Upgrades[id].Name, Upgrades[id].Blurb)
		rows[id].Buy.Activated:Connect(function()
			Remotes.BuyUpgrade:FireServer(id)
		end)
	end
	-- Rebirth wipes progress, so it takes two presses
	local rebirth = row(#Upgrades.Order + 1, "Rebirth", string.format("Start over with +%d%% income, forever.", (Upgrades.Rebirth.IncomeBonus or 0.5) * 100))
	local confirmUntil = 0

	Layout.Bind(function()
		open.Text = "Upgrades" .. Layout.Hint("G", "Y")
		if Layout.Small then
			open.AnchorPoint, open.Position, open.Size = Vector2.new(1, 0), UDim2.new(1, -12, 0, 6), UDim2.fromOffset(126, 38)
			badge.Position = UDim2.new(1, -136, 0, 8)
			-- Between the thumbs, and above the hotbar
			panel.AnchorPoint, panel.Position, panel.Size = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 4), UDim2.new(0.64, 0, 1, -74)
			title.Position, title.Size = UDim2.fromOffset(14, 6), UDim2.new(0.6, 0, 0, 28)
			close.Position, close.Size = UDim2.new(1, -8, 0, 6), UDim2.fromOffset(44, 32)
			list.Position, list.Size = UDim2.fromOffset(8, 44), UDim2.new(1, -16, 1, -50)
		else
			if Layout.Touch then
				open.AnchorPoint, open.Position = Vector2.new(1, 0), UDim2.new(1, -16, 0.45, 0)
				badge.Position = UDim2.new(1, -164, 0.45, 2)
			else
				open.AnchorPoint, open.Position = Vector2.new(0, 0.5), UDim2.new(0, 16, 0.5, 0)
				badge.Position = UDim2.new(0, 164, 0.5, -25)
			end
			open.Size = UDim2.fromOffset(150, 54)
			panel.AnchorPoint, panel.Position, panel.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.new(0.92, 0, 0.8, 0)
			title.Position, title.Size = UDim2.fromOffset(24, 12), UDim2.new(0.6, 0, 0, 46)
			close.Position, close.Size = UDim2.new(1, -14, 0, 12), UDim2.fromOffset(52, 46)
			list.Position, list.Size = UDim2.fromOffset(14, 68), UDim2.new(1, -28, 1, -80)
		end
		for _, frame in frames do
			frame.Size = UDim2.new(1, -12, 0, if Layout.Small then 56 else 76)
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
			rows[id].Name.Text = string.format("%s  %d/%d", upgrade.Name, level, upgrade.Max)
			rows[id].Buy.Text = if maxed then "MAX" else Format.Cash(cost)
			rows[id].Buy.BackgroundColor3 = if can then Theme.Green else Theme.Grey
		end
		local cost = Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0)
		rebirth.Buy.Text = if os.clock() < confirmUntil then "Lose all? Yes!" else Format.Cash(cost)
		rebirth.Buy.BackgroundColor3 = if cash < cost then Theme.Grey else Theme.Gold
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
				Sounds.Chime(4, 1)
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
			Banner.Show("REBIRTH!", Theme.Gold, 3, string.format("+%d%% income, forever", rebirths * (Upgrades.Rebirth.IncomeBonus or 0.5) * 100))
			CameraFx.Fov(18)
			Sounds.Chime(10, 1.3)
		end
		refresh()
	end)
	panel:GetPropertyChangedSignal("Visible"):Connect(refresh)
	refresh()

	local function toggle()
		panel.Visible = not panel.Visible
		Sounds.Play(Sounds.Tick, 0.6, if panel.Visible then 1.3 else 1)
		if panel.Visible then
			panelScale.Scale = 0.85
			TweenService:Create(panelScale, TweenInfo.new(0.2, Enum.EasingStyle.Back), { Scale = 1 }):Play()
			if Layout.Gamepad then
				GuiService.SelectedObject = rows[Upgrades.Order[1]].Buy
			end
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
