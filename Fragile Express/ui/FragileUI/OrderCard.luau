--!nonstrict
-- OrderCard screen: the crew's active order (package, destination, fragility, rule, estimated
-- payout, timer, live integrity while the package is in flight).
-- ScreenGui name: "OrderCard" (from the design doc). Top-center of the screen.
-- Data: OrdersUpdated.Active and PackageDamaged, via OrderState.

local RunService = game:GetService("RunService")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local OrderState = require(script.Parent.OrderState)

local OrderCard = {}
OrderCard.__index = OrderCard

function OrderCard.new()
	local self = setmetatable({}, OrderCard)
	local gui = Util.screenGui("OrderCard", 2)
	self.gui = gui

	local card = Util.create("Frame", {
		Name = "Card",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 8),
		Size = UDim2.fromOffset(300, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Colors.Panel,
		Parent = gui,
	}, { Util.corner(), Util.padding(10), Util.list(Enum.FillDirection.Vertical, 4) })
	self.cardStroke = Util.stroke(3)
	self.cardStroke.Parent = card
	Util.autoScale(card)
	self.card = card

	-- Header row: "CURRENT ORDER" + timer
	local header = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 18), LayoutOrder = 1, Parent = card })
	Util.label({ Text = "📦 CURRENT ORDER", TextSize = 14, Font = Theme.FontBody, TextColor3 = Theme.Colors.Primary, Size = UDim2.fromScale(0.7, 1), Parent = header })
	self.timerLabel = Util.label({
		Text = "",
		TextSize = 18,
		TextXAlignment = Enum.TextXAlignment.Right,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromScale(0.3, 1),
		Parent = header,
	})

	self.emptyLabel = Util.label({
		Text = "No order yet. Grab one at the Order Board!",
		TextSize = 16,
		TextWrapped = true,
		TextColor3 = Theme.Colors.TextDim,
		Size = UDim2.new(1, 0, 0, 40),
		LayoutOrder = 2,
		Parent = card,
	})

	-- Details (hidden while empty)
	local details = Util.create("Frame", {
		Name = "Details",
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		LayoutOrder = 3,
		Visible = false,
		Parent = card,
	}, { Util.list(Enum.FillDirection.Vertical, 4) })
	self.details = details

	self.rarityLabel = Util.label({ Text = "", TextSize = 15, LayoutOrder = 0, Size = UDim2.new(1, 0, 0, 16), Visible = false, Parent = details })
	self.packageLabel = Util.label({ Text = "Package", TextSize = 24, LayoutOrder = 1, Size = UDim2.new(1, 0, 0, 28), Parent = details })
	self.destLabel = Util.label({ Text = "📍 Destination", TextSize = 16, Font = Theme.FontBody, LayoutOrder = 2, Size = UDim2.new(1, 0, 0, 20), TextTruncate = Enum.TextTruncate.AtEnd, Parent = details })

	-- Fragility row: label + 5 pips
	local fragRow = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 20), LayoutOrder = 3, Parent = details })
	local pipHolder = Util.create("Frame", {
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(110, 16),
		Position = UDim2.fromOffset(0, 2),
		Parent = fragRow,
	}, { Util.list(Enum.FillDirection.Horizontal, 4, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Center) })
	self.pips = {}
	for i = 1, 5 do
		self.pips[i] = Util.create("Frame", {
			Name = "Pip" .. i,
			BackgroundColor3 = Theme.Colors.StarEmpty,
			Size = UDim2.fromOffset(18, 14),
			LayoutOrder = i,
			Parent = pipHolder,
		}, { Util.corner(UDim.new(0, 4)), Util.stroke(2) })
	end
	self.fragLabel = Util.label({ Text = "Sturdy", TextSize = 16, Position = UDim2.fromOffset(118, 0), Size = UDim2.new(1, -118, 1, 0), Parent = fragRow })

	-- Integrity bar (shown when integrityLeft is sent)
	local intRow = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 18), LayoutOrder = 4, Visible = false, Parent = details })
	local intBar = Util.create("Frame", {
		BackgroundColor3 = Theme.Colors.PanelDark,
		Size = UDim2.new(1, -54, 0, 14),
		Position = UDim2.fromOffset(0, 2),
		Parent = intRow,
	}, { Util.corner(UDim.new(1, 0)), Util.stroke(2) })
	self.intFill = Util.create("Frame", { BackgroundColor3 = Theme.Colors.Success, Size = UDim2.fromScale(1, 1), Parent = intBar }, { Util.corner(UDim.new(1, 0)) })
	self.intLabel = Util.label({ Text = "100%", TextSize = 15, TextXAlignment = Enum.TextXAlignment.Right, AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.new(0, 50, 1, 0), Parent = intRow })
	self.intRow = intRow

	self.ruleLabel = Util.label({ Text = "", TextSize = 13, Font = Theme.FontBody, TextColor3 = Theme.Colors.Warning, TextWrapped = true, LayoutOrder = 5, Size = UDim2.new(1, 0, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, Visible = false, Parent = details })
	self.payLabel = Util.label({ Text = "Pays $0", TextSize = 18, TextColor3 = Theme.Colors.Cash, LayoutOrder = 6, Size = UDim2.new(1, 0, 0, 22), Parent = details })

	self.order = nil
	self.timerConn = nil

	OrderState.Changed:Connect(function()
		self:setOrder(OrderState.Active)
	end)

	return self
end

function OrderCard:setOrder(order)
	local isNew = order and (not self.order or self.order.id ~= order.id)
	self.order = order
	if self.timerConn then
		self.timerConn:Disconnect()
		self.timerConn = nil
	end
	self.timerLabel.Text = ""

	if not order then
		self.details.Visible = false
		self.emptyLabel.Visible = true
		return
	end
	self.details.Visible = true
	self.emptyLabel.Visible = false

	self.packageLabel.Text = order.packageName or "Package"
	local rarity = Theme.Rarity[order.rarity or "Common"] or Theme.Rarity.Common
	self.rarityLabel.Visible = order.rarity ~= nil and order.rarity ~= "Common"
	self.rarityLabel.Text = ("✦ %s  ·  x%s pay"):format(string.upper(rarity.label), tostring(order.rarityPay or 1))
	self.rarityLabel.TextColor3 = rarity.color
	self.packageLabel.TextColor3 = if order.rarity and order.rarity ~= "Common" then rarity.color else Theme.Colors.Text
	local dest = order.destination or "Somewhere"
	if order.zone then
		dest ..= "  ·  " .. order.zone
	end
	self.destLabel.Text = "📍 " .. dest

	local frag = math.clamp(order.fragility or 1, 1, 5)
	for i, pip in self.pips do
		pip.BackgroundColor3 = if i <= frag then Theme.FragilityColors[frag] else Theme.Colors.StarEmpty
	end
	self.fragLabel.Text = Theme.FragilityLabels[frag]
	self.fragLabel.TextColor3 = Theme.FragilityColors[frag]

	local maxI = order.maxIntegrity or order.integrity
	if order.integrityLeft and maxI and maxI > 0 then
		local pct = math.clamp(order.integrityLeft / maxI, 0, 1)
		self.intRow.Visible = true
		Util.tween(self.intFill, 0.25, {
			Size = UDim2.fromScale(pct, 1),
			BackgroundColor3 = if pct >= 0.8 then Theme.Colors.Success elseif pct >= 0.4 then Theme.Colors.Warning else Theme.Colors.Danger,
		})
		self.intLabel.Text = ("%d%%"):format(math.floor(pct * 100 + 0.5))
	else
		self.intRow.Visible = false
	end

	self.ruleLabel.Visible = order.ruleText ~= nil
	self.ruleLabel.Text = if order.ruleText then "⚠ " .. order.ruleText else ""
	self.payLabel.Text = "Pays about " .. Util.formatCash(order.payout or 0)

	if order.deadline then
		self.timerConn = RunService.Heartbeat:Connect(function()
			local left = order.deadline - workspace:GetServerTimeNow()
			self.timerLabel.Text = "⏱ " .. Util.formatTime(left)
			self.timerLabel.TextColor3 = if left <= 10 then Theme.Colors.Danger else Theme.Colors.Text
		end)
	end

	if isNew then
		self.cardStroke.Color = Theme.Colors.Primary
		self.cardStroke.Thickness = 5
		Util.tween(self.cardStroke, 0.8, { Color = Theme.Colors.Stroke, Thickness = 3 })
		self.card.Position = UDim2.new(0.5, 0, 0, -20)
		Util.tween(self.card, 0.4, { Position = UDim2.new(0.5, 0, 0, 8) }, Enum.EasingStyle.Back)
	end
end

return OrderCard
