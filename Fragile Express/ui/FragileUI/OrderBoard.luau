--!nonstrict
-- OrderBoard screen: pick one of the crew's 3 offers, or drop the current order.
-- ScreenGui "OrderBoard". Opened by OpenOrderBoard (Order Board ProximityPrompt); the offers
-- come from OrdersUpdated via OrderState. Accept fires AcceptOrder(offerId); Drop fires
-- AcceptOrder(nil).

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local OrderState = require(script.Parent.OrderState)
local Company = require(script.Parent.Company)

local OrderBoard = {}
OrderBoard.__index = OrderBoard

function OrderBoard.new()
	local self = setmetatable({}, OrderBoard)
	local gui = Util.screenGui("OrderBoard", 5)
	self.gui = gui

	self.modal = Util.modal(gui, { title = "ORDER BOARD", size = Vector2.new(600, 392), accent = Theme.Colors.Primary })
	local c = self.modal.content

	-- Top strip: current order + Drop button
	local strip = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 34), Parent = c })
	self.activeLabel = Util.label({ Text = "", TextSize = 16, TextTruncate = Enum.TextTruncate.AtEnd, Size = UDim2.new(1, -130, 1, 0), Parent = strip })
	self.dropButton = Util.button({
		Text = "Drop order",
		TextSize = 16,
		BackgroundColor3 = Theme.Colors.Danger,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(120, 34),
		Parent = strip,
	}, function()
		Remotes.fire(Remotes.Names.AcceptOrder, nil)
	end)

	self.list = Util.create("ScrollingFrame", {
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.fromOffset(0, 40),
		Size = UDim2.new(1, 0, 1, -40),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.X,
		ScrollingDirection = Enum.ScrollingDirection.X,
		ScrollBarThickness = 6,
		Parent = c,
	}, { Util.list(Enum.FillDirection.Horizontal, 10, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Center) })

	Remotes.on(Remotes.Names.OpenOrderBoard, function()
		self:render()
		self.modal.open()
	end)
	OrderState.Changed:Connect(function()
		if self.modal.isOpen() then
			self:render()
		end
	end)
	return self
end

function OrderBoard:_card(order, index: number, busy: boolean)
	local frag = math.clamp(order.fragility or 1, 1, 5)
	local card = Util.create("Frame", {
		Name = "Order" .. index,
		BackgroundColor3 = Theme.Colors.PanelLight,
		Size = UDim2.fromOffset(180, 250),
		LayoutOrder = index,
		Parent = self.list,
	}, { Util.corner(), Util.stroke(3), Util.padding(8), Util.list(Enum.FillDirection.Vertical, 4, Enum.HorizontalAlignment.Center) })

	local rarity = Theme.Rarity[order.rarity or "Common"] or Theme.Rarity.Common
	local fancy = order.rarity ~= nil and order.rarity ~= "Common"
	if fancy then
		card:FindFirstChildOfClass("UIStroke").Color = rarity.color
		card.Size = UDim2.fromOffset(180, 268)
		Util.label({ Text = "✦ " .. string.upper(rarity.label), TextSize = 14, TextColor3 = rarity.color, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 14), LayoutOrder = 0, Parent = card })
	end
	Util.label({ Text = order.packageName, TextSize = 20, TextColor3 = if fancy then rarity.color else Theme.Colors.Text, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true, Size = UDim2.new(1, 0, 0, 44), LayoutOrder = 1, Parent = card })
	Util.label({
		Text = "📍 " .. order.destination .. (if order.zone then "\n" .. order.zone else ""),
		TextSize = 13,
		Font = Theme.FontBody,
		TextXAlignment = Enum.TextXAlignment.Center,
		TextWrapped = true,
		Size = UDim2.new(1, 0, 0, 34),
		LayoutOrder = 2,
		Parent = card,
	})
	Util.label({ Text = Theme.FragilityLabels[frag], TextSize = 15, TextColor3 = Theme.FragilityColors[frag], TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 18), LayoutOrder = 3, Parent = card })
	local pips = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 14), LayoutOrder = 4, Parent = card }, { Util.list(Enum.FillDirection.Horizontal, 4, Enum.HorizontalAlignment.Center) })
	for i = 1, 5 do
		Util.create("Frame", {
			BackgroundColor3 = if i <= frag then Theme.FragilityColors[frag] else Theme.Colors.StarEmpty,
			Size = UDim2.fromOffset(16, 12),
			LayoutOrder = i,
			Parent = pips,
		}, { Util.corner(UDim.new(0, 4)), Util.stroke(2) })
	end
	local warnText = order.ruleText or ""
	if order.rule == "NeedsCannon" and not Company.ownsLauncher("Cannon") then
		warnText = "Needs a Cannon (you don't own one yet)"
	end
	Util.label({ Text = warnText, TextSize = 12, Font = Theme.FontBody, TextColor3 = Theme.Colors.Warning, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true, Size = UDim2.new(1, 0, 0, 30), LayoutOrder = 5, Parent = card })
	Util.label({ Text = "~" .. Util.formatCash(order.payout), TextSize = 22, TextColor3 = Theme.Colors.Cash, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 24), LayoutOrder = 6, Parent = card })

	local btn = Util.button({
		Text = if busy then "Finish current first" else "ACCEPT",
		TextSize = if busy then 14 else 20,
		TextWrapped = true,
		BackgroundColor3 = Theme.Colors.Success,
		Size = UDim2.new(1, 0, 0, 40),
		LayoutOrder = 7,
		Parent = card,
	}, function()
		Remotes.fire(Remotes.Names.AcceptOrder, order.id)
		self.modal.close()
	end)
	if busy then
		Util.setButtonEnabled(btn, false)
	end
end

function OrderBoard:render()
	for _, c in self.list:GetChildren() do
		if c:IsA("GuiObject") then
			c:Destroy()
		end
	end
	local active = OrderState.Active
	self.activeLabel.Text = if active then ("Current: %s to %s"):format(active.packageName, active.destination) else "Pick an order for your crew."
	self.activeLabel.TextColor3 = if active then Theme.Colors.Primary else Theme.Colors.TextDim
	self.dropButton.Visible = active ~= nil
	for i, order in OrderState.Offers do
		self:_card(order, i, active ~= nil)
	end
	if #OrderState.Offers == 0 then
		Util.label({ Text = "No orders right now. Check back in a moment!", TextSize = 18, TextColor3 = Theme.Colors.TextDim, Size = UDim2.fromOffset(560, 40), Parent = self.list })
	end
end

return OrderBoard
