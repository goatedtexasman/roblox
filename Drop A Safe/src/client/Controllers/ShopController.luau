--[[
	The board that UPGRADES and SHOP both open, and the tabs along its top. Each button shows
	only its own tabs. The buttons themselves are in Shop/SideButtons.
	Each tab is a file in Shop/ that returns New(parent, board), which returns a page:
	  Frame          this file places it and shows or hides it
	  Layout(small)  sizes what is inside; small means a phone
	  Refresh()      called every time the page is shown
	  First()        the button a gamepad starts on, or nil
	  Ready()        optional; false hides the tab
	  Wide           optional; true gives the page nearly the whole screen
	board has Show(page), Close() and SetBadge(on), the green dot on UPGRADES.
]]
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local SideButtons = require(script.Parent.Parent.Shop.SideButtons)

local ShopController = {}
local player = Players.LocalPlayer
local panel

-- In order: name, file, and the button that shows it. A tab whose file does not exist is left out.
local TABS = {
	{ "UPGRADES", "UpgradesPage", "Upgrades" }, { "REBIRTH", "PerksPage", "Upgrades" },
	{ "PASSES", "PassPage", "Shop" }, { "VAULT", "VaultPage", "Shop" }, { "PETS", "PetsPage", "Shop" }, { "CODES", "CodesPage", "Shop" },
}

function ShopController.IsOpen()
	return panel ~= nil and panel.Visible
end

function ShopController.Start()
	local screen = Theme.Screen("Shop", 5)
	local toggle -- below
	local badge = SideButtons.New(screen, function()
		toggle("Upgrades")
	end, function()
		toggle("Shop")
	end).Badge -- shows up when an upgrade is affordable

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
				other.Tab.Visible = other.Group == tabbed.Group and (other.Ready == nil or other.Ready())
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
			page.Group = tab[3]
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
		if small then
			awning.Position, awning.Size = UDim2.new(), UDim2.new(1, 0, 0, 14)
			tabRow.Position, tabRow.Size = UDim2.fromOffset(12, 17), UDim2.new(1, -70, 0, 28)
			close.Position, close.Size, close.TextSize = UDim2.new(1, -8, 0, 18), UDim2.fromOffset(40, 27), 18
			pagePosition, pageSize = UDim2.fromOffset(8, 50), UDim2.new(1, -14, 1, -56)
		else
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

	-- The first tab of a button that has something to show
	local function firstOf(group)
		for _, page in pages do
			if page.Group == group and (page.Ready == nil or page.Ready()) then
				return page
			end
		end
	end

	-- Pressing the other button turns the open board over instead of closing it
	function toggle(group)
		if player:GetAttribute("Cutscene") then
			return
		end
		local first = firstOf(group)
		if panel.Visible and (current.Under or current).Group ~= group then
			board.Show(first)
			task.spawn(sizeTabs)
			Sounds.Cue("Open")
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
			board.Show(first)
			task.spawn(sizeTabs)
		end
	end
	panel:GetPropertyChangedSignal("Visible"):Connect(function()
		local selected = GuiService.SelectedObject
		if not panel.Visible and selected and selected:IsDescendantOf(panel) then
			GuiService.SelectedObject = nil
		end
	end)
	close.Activated:Connect(function()
		toggle((current.Under or current).Group)
	end)
	UserInputService.InputBegan:Connect(function(input, handled)
		-- With a button selected the gamepad may count as handled, but these must still work
		if input.KeyCode == Enum.KeyCode.ButtonY or (input.KeyCode == Enum.KeyCode.G and not handled) then
			toggle("Upgrades")
		elseif (input.KeyCode == Enum.KeyCode.DPadLeft and not panel.Visible) or (input.KeyCode == Enum.KeyCode.B and not handled) then
			-- With the board open the D-pad moves between its buttons
			toggle("Shop")
		elseif input.KeyCode == Enum.KeyCode.ButtonB and panel.Visible then
			-- After every other listener, so DropController still sees the panel open
			task.defer(function()
				panel.Visible = false
			end)
		end
	end)
end

return ShopController
