--[[
	The shop board, the button that opens it and the tabs along its top.
	Each tab is a file in Shop/ that returns New(parent, board), which returns a page:
	  Frame          this file places it and shows or hides it
	  Layout(small)  sizes what is inside; small means a phone
	  Refresh()      called every time the page is shown
	  First()        the button a gamepad starts on, or nil
	  Ready()        optional; false hides the tab
	  Wide           optional; true gives the page nearly the whole screen
	board has Show(page), Close() and SetBadge(on), the green dot on the button.
]]
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local ShopController = {}
local player = Players.LocalPlayer
local panel

-- In order. A tab whose file does not exist is left out.
local TABS = { { "UPGRADES", "UpgradesPage" }, { "PASSES", "PassPage" }, { "VAULT", "VaultPage" }, { "PETS", "PetsPage" }, { "CODES", "CodesPage" } }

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
	local limit = Theme.New("UISizeConstraint", { Parent = panel, MaxSize = Vector2.new(580, 486) })
	local panelScale = Theme.New("UIScale", { Parent = panel })
	local awning = Sign.Awning({ Name = "Awning", Parent = panel }, 16)
	local chase = Sign.Bulbs({ Name = "Bulbs", Parent = panel, ZIndex = 4, AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.new(1, 0, 0, 14) }, 17, 11)
	chase()
	-- The tabs are the board's heading: the open one is gold
	local tabRow = Theme.New("Frame", { Name = "Tabs", Parent = panel, BackgroundTransparency = 1 }, {
		Theme.New("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local close = Theme.New("TextButton", {
		Name = "Close", Parent = panel, Text = "X", FontFace = Theme.Font, TextColor3 = Theme.Gold, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, AnchorPoint = Vector2.new(1, 0),
	}, { Theme.Corner(), Theme.Stroke(2, Theme.Gold, true) })
	local pages = {} -- every page, with or without a tab
	local current
	local pagePosition, pageSize = UDim2.new(), UDim2.new()
	local badgeOn = false
	local board = {}

	local function sizeBoard()
		local wide, small = current ~= nil and current.Wide, Layout.Small
		limit.MaxSize = if wide then Vector2.new(math.huge, math.huge) else Vector2.new(820, 620)
		if small and not wide then
			-- Between the thumbs, and above the hotbar
			panel.AnchorPoint, panel.Position, panel.Size = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 8), UDim2.new(0.64, 0, 1, -78)
		else
			panel.AnchorPoint, panel.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
			panel.Size = if small then UDim2.new(1, -16, 1, -16) elseif wide then UDim2.fromScale(0.92, 0.88) else UDim2.fromScale(0.92, 0.86)
		end
	end

	-- As big as fits next to the X
	local function sizeTabs()
		local size = if Layout.Small then 21 else 38
		for _ = 1, 4 do
			for _, page in pages do
				if page.Tab then
					page.Tab.TextSize = size
				end
			end
			task.wait()
			local width, room = tabRow.UIListLayout.AbsoluteContentSize.X, tabRow.AbsoluteSize.X
			if width <= room or room <= 0 then
				break
			end
			size = math.floor(size * room / width)
		end
	end

	-- Turns the board to one page
	function board.Show(page)
		current = page
		-- A page opened from another one (the odds) keeps that one's tab lit
		local tabbed = page.Under or page
		for _, other in pages do
			other.Frame.Visible = other == page
			if other.Tab then
				other.Tab.Visible = other.Ready == nil or other.Ready()
				other.Tab.TextColor3 = if other == tabbed then Theme.Gold else Theme.Muted
			end
		end
		sizeBoard()
		page.Refresh()
		if Layout.Gamepad and panel.Visible then
			GuiService.SelectedObject = page.First()
		end
	end
	function board.Close()
		panel.Visible = false
	end
	function board.SetBadge(on)
		badgeOn = on
		badge.Visible = on and not panel.Visible
	end
	-- A page made by another page, without a tab of its own
	function board.Add(page, under)
		page.Under = under
		table.insert(pages, page)
		page.Frame.Visible = false
	end

	for i, tab in TABS do
		local file = script.Parent.Parent.Shop:FindFirstChild(tab[2])
		if file then
			local page = require(file).New(panel, board)
			page.Tab = Theme.New("TextButton", { Name = tab[1], Parent = tabRow, LayoutOrder = i, Text = tab[1], FontFace = Theme.Font, BackgroundTransparency = 1, AutomaticSize = Enum.AutomaticSize.X, Size = UDim2.fromScale(0, 1) }, {
				Theme.New("UIPadding", { PaddingRight = UDim.new(0, 18) }),
			})
			page.Tab.Activated:Connect(function()
				if current ~= page then
					board.Show(page)
					Sounds.Cue("Open")
				end
			end)
			board.Add(page)
		end
	end
	current = pages[1]

	Layout.Bind(function()
		local small = Layout.Small
		sizeBoard()
		local key = Layout.Key("G", "Y")
		openKey.Visible, openKey.Text = key ~= nil, key or ""
		open.TextSize = if small then 21 else 32
		if small then
			open.AnchorPoint, open.Position, open.Size = Vector2.new(1, 0), UDim2.new(1, -12, 0, 6), UDim2.fromOffset(126, 38)
			badge.Position = UDim2.new(1, -136, 0, 8)
			awning.Position, awning.Size = UDim2.new(), UDim2.new(1, 0, 0, 14)
			tabRow.Position, tabRow.Size = UDim2.fromOffset(12, 17), UDim2.new(1, -70, 0, 28)
			close.Position, close.Size, close.TextSize = UDim2.new(1, -8, 0, 18), UDim2.fromOffset(40, 27), 18
			pagePosition, pageSize = UDim2.fromOffset(8, 50), UDim2.new(1, -14, 1, -56)
		else
			if Layout.Touch then
				open.AnchorPoint, open.Position = Vector2.new(1, 0), UDim2.new(1, -16, 0.45, 0)
				badge.Position = UDim2.new(1, -164, 0.45, 2)
			else
				open.AnchorPoint, open.Position = Vector2.new(0, 0.5), UDim2.new(0, 18, 0.5, 0)
				badge.Position = UDim2.new(0, 18, 0.5, -25)
			end
			open.Size = UDim2.fromOffset(150, 52)
			awning.Position, awning.Size = UDim2.new(), UDim2.new(1, 0, 0, 30)
			tabRow.Position, tabRow.Size = UDim2.fromOffset(18, 34), UDim2.new(1, -90, 0, 52)
			close.Position, close.Size, close.TextSize = UDim2.new(1, -14, 0, 42), UDim2.fromOffset(40, 38), 24
			pagePosition, pageSize = UDim2.fromOffset(14, 92), UDim2.new(1, -22, 1, -104)
		end
		for _, page in pages do
			page.Frame.Position, page.Frame.Size = pagePosition, pageSize
			page.Layout(small)
		end
		task.spawn(sizeTabs)
	end)

	panel:GetPropertyChangedSignal("Visible"):Connect(function()
		board.SetBadge(badgeOn)
	end)

	local function toggle()
		if player:GetAttribute("Cutscene") then
			return
		end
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
			board.Show(pages[1])
			task.spawn(sizeTabs)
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
