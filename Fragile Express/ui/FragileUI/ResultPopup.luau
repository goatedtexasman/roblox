--!nonstrict
-- ResultPopup screen: shown after every delivery to every crew member.
-- ScreenGui name: "ResultPopup" (from the design doc).
--
-- Listens to DeliveryResolved (OrderService). Server fields used:
--   Result ("Perfect"|"Good"|"Dented"|"Broken"|"Missed"), Reason, PackageName, DestinationName,
--   IntegrityFraction (0..1), Bullseye, Stars, OrderContinues,
--   Payout = { Base, ZoneMultiplier, ResultPay, Bullseye, CrewBonus, DoubleCash, Total } or nil,
--   Paid = { [tostring(userId)] = { Cash, Stars } }
-- The company (host) gets Payout.Total; a guest gets a 25% Paycheck into their own company,
-- which is Paid[myUserId].Cash.

local Players = game:GetService("Players")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)

local ResultPopup = {}
ResultPopup.__index = ResultPopup

local AUTO_CLOSE_SECONDS = 7

local function tag(parent: Instance, text: string, color: Color3, order: number)
	local f = Util.create("Frame", {
		BackgroundColor3 = color,
		Size = UDim2.fromOffset(0, 26),
		AutomaticSize = Enum.AutomaticSize.X,
		LayoutOrder = order,
		Parent = parent,
	}, {
		Util.corner(UDim.new(1, 0)),
		Util.stroke(2),
		Util.create("UIPadding", { PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }),
	})
	Util.label({ Text = text, TextSize = 15, AutomaticSize = Enum.AutomaticSize.X, Size = UDim2.fromScale(0, 1), Parent = f })
	return f
end

function ResultPopup.new()
	local self = setmetatable({}, ResultPopup)
	local gui = Util.screenGui("ResultPopup", 10)
	self.gui = gui
	self.queue = {}
	self.showing = false

	local modal = Util.modal(gui, {
		title = "DELIVERY",
		size = Vector2.new(440, 420),
		accent = Theme.Colors.Primary,
		closable = false,
		exclusive = false,
		onClose = function()
			self.showing = false
			self:_next()
		end,
	})
	self.modal = modal
	local c = modal.content
	Util.list(Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Center).Parent = c

	self.quip = Util.label({ Text = "", TextSize = 16, Font = Theme.FontBody, TextXAlignment = Enum.TextXAlignment.Center, TextColor3 = Theme.Colors.TextDim, TextWrapped = true, Size = UDim2.new(1, 0, 0, 20), LayoutOrder = 1, Parent = c })

	local starRow = Util.create("Frame", {
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 60),
		LayoutOrder = 2,
		Parent = c,
	}, { Util.list(Enum.FillDirection.Horizontal, 10, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Center) })
	self.stars = {}
	for i = 1, 3 do
		self.stars[i] = Util.label({
			Name = "Star" .. i,
			Text = "★",
			TextSize = 56,
			TextColor3 = Theme.Colors.StarEmpty,
			TextXAlignment = Enum.TextXAlignment.Center,
			Size = UDim2.fromOffset(60, 60),
			LayoutOrder = i,
			StrokeThickness = 3,
			Parent = starRow,
		})
	end

	-- Package condition bar
	local condRow = Util.create("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 42), LayoutOrder = 3, Parent = c })
	self.condTitle = Util.label({ Text = "Package condition", TextSize = 14, Font = Theme.FontBody, TextColor3 = Theme.Colors.TextDim, Size = UDim2.new(1, 0, 0, 16), Parent = condRow })
	local condBar = Util.create("Frame", {
		BackgroundColor3 = Theme.Colors.PanelDark,
		Position = UDim2.fromOffset(0, 18),
		Size = UDim2.new(1, 0, 0, 22),
		Parent = condRow,
	}, { Util.corner(UDim.new(1, 0)), Util.stroke(2) })
	self.condFill = Util.create("Frame", { BackgroundColor3 = Theme.Colors.Success, Size = UDim2.fromScale(0, 1), Parent = condBar }, { Util.corner(UDim.new(1, 0)) })
	self.condText = Util.label({ Text = "0%", TextSize = 16, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.fromScale(1, 1), ZIndex = 2, Parent = condBar })
	self.condRow = condRow

	-- Payout
	self.payoutShown = Util.create("NumberValue", { Value = 0 })
	self.payoutLabel = Util.label({ Text = "+$0", TextSize = 34, TextColor3 = Theme.Colors.Cash, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 38), LayoutOrder = 4, StrokeThickness = 3, Parent = c })
	self.payoutShown.Changed:Connect(function(v)
		self.payoutLabel.Text = "+" .. Util.formatCash(v) .. " to Company"
	end)

	local tagList = Util.list(Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Center)
	tagList.Wraps = true
	self.tags = Util.create("Frame", {
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 26),
		AutomaticSize = Enum.AutomaticSize.Y,
		LayoutOrder = 5,
		Parent = c,
	}, { tagList })

	self.extraLabel = Util.label({ Text = "", TextSize = 15, Font = Theme.FontBody, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true, Size = UDim2.new(1, 0, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, LayoutOrder = 6, Parent = c })

	self.continueButton = Util.button({
		Name = "Continue",
		Text = "CONTINUE",
		TextSize = 22,
		BackgroundColor3 = Theme.Colors.Success,
		Size = UDim2.fromOffset(200, 46),
		LayoutOrder = 7,
		Parent = c,
	}, function()
		self.modal.close()
	end)

	Remotes.on(Remotes.Names.DeliveryResolved, function(info)
		self:push(ResultPopup.fromServer(info or {}))
	end)

	return self
end

local REASON_TEXT = {
	OutsideZone = "It bounced out of the Drop Zone.",
	DidNotSettle = "It didn't settle in the Drop Zone in time.",
	Lost = "The package was lost.",
	UpsideDown = "It landed upside down.",
	TimeUp = "Time ran out on this order.",
	CarrierLeft = "The courier left the game.",
}

-- Server DeliveryResolved info -> popup data
function ResultPopup.fromServer(info)
	local me = tostring(Players.LocalPlayer.UserId)
	local payout = info.Payout or {}
	local mine = info.Paid and info.Paid[me]
	local isHost = Players.LocalPlayer:GetAttribute("CrewHostUserId") == nil
		or Players.LocalPlayer:GetAttribute("CrewHostUserId") == Players.LocalPlayer.UserId
	local reason = info.Reason and (REASON_TEXT[info.Reason] or tostring(info.Reason)) or nil
	if info.OrderContinues then
		reason = (if reason then reason .. " " else "") .. "The order is still yours, launch again!"
	end
	return {
		result = info.Result,
		packageName = info.PackageName,
		integrityPercent = (info.IntegrityFraction or 0) * 100,
		cash = payout.Total or 0,
		stars = info.Stars,
		bullseye = info.Bullseye and (payout.Total or 0) > 0,
		crewBonus = payout.CrewBonus,
		doubleCash = payout.DoubleCash,
		paycheck = if not isHost and mine then mine.Cash else nil,
		reason = reason,
		rarity = info.Rarity,
		rarityPay = payout.RarityMultiplier,
		comboLinks = info.ComboLinks or 0,
		comboBonus = payout.ComboBonus or 0,
		caught = info.Caught == true,
	}
end

function ResultPopup:push(data)
	table.insert(self.queue, data or {})
	if not self.showing then
		self:_next()
	end
end

function ResultPopup:_next()
	local data = table.remove(self.queue, 1)
	if not data then
		return
	end
	self.showing = true
	self:_show(data)
end

function ResultPopup:_show(data)
	local info = Theme.Results[data.result] or Theme.Results.Good
	local starsEarned = data.stars or info.stars
	local starCount = math.clamp(info.stars, 0, 3)

	self.modal.titleLabel.Text = info.title
	self.modal.header.BackgroundColor3 = info.color
	for _, f in self.modal.header:GetChildren() do
		if f:IsA("Frame") then
			f.BackgroundColor3 = info.color
		end
	end
	self.quip.Text = (if data.packageName then data.packageName .. ": " else "") .. info.quip

	-- stars reset
	for _, s in self.stars do
		s.TextColor3 = Theme.Colors.StarEmpty
		s.TextSize = 56
	end

	-- condition
	local missed = data.result == "Missed"
	self.condRow.Visible = not missed
	local pct = math.clamp(data.integrityPercent or 0, 0, 100)
	self.condFill.Size = UDim2.fromScale(0, 1)
	self.condText.Text = "0%"

	-- payout
	self.payoutShown.Value = 0
	self.payoutLabel.Text = "+$0 to Company"
	self.payoutLabel.Visible = (data.cash or 0) > 0 or not missed

	for _, t in self.tags:GetChildren() do
		if t:IsA("Frame") then
			t:Destroy()
		end
	end
	local order = 0
	local function addTag(text, color)
		order += 1
		tag(self.tags, text, color, order)
	end
	if data.rarity and data.rarity ~= "Common" and Theme.Rarity[data.rarity] then
		addTag(("✦ %s x%s"):format(Theme.Rarity[data.rarity].label, tostring(data.rarityPay or "")), Theme.Rarity[data.rarity].color)
	end
	if data.caught then
		addTag("🥅 Caught!", Theme.Colors.Secondary)
	end
	if data.comboLinks and data.comboLinks > 0 then
		addTag(("🔁 Relay x%d +%d%%"):format(data.comboLinks, math.floor((data.comboBonus or 0) * 100 + 0.5)), Theme.Colors.Purple)
	end
	if data.bullseye then
		addTag("🎯 Bullseye +20%", Theme.Colors.Danger)
	end
	if data.crewBonus and data.crewBonus > 0 then
		addTag(("👥 Crew +%d%%"):format(math.floor(data.crewBonus * 100 + 0.5)), Theme.Colors.Secondary)
	end
	if data.doubleCash then
		addTag("💰 2x Cash", Theme.Colors.Purple)
	end
	if starsEarned > 0 then
		addTag(("+%d ★"):format(starsEarned), Theme.Colors.Gold)
	end
	self.tags.Visible = order > 0

	local extras = {}
	if data.paycheck and data.paycheck > 0 then
		table.insert(extras, ("+%s Paycheck to your own company"):format(Util.formatCash(data.paycheck)))
	end
	if data.reason then
		table.insert(extras, data.reason)
	end
	self.extraLabel.Text = table.concat(extras, "  ·  ")
	self.extraLabel.Visible = #extras > 0

	self.modal.open()

	-- animation sequence
	local token = {}
	self.token = token
	task.spawn(function()
		task.wait(0.3)
		for i = 1, starCount do
			if self.token ~= token then
				return
			end
			local s = self.stars[i]
			s.TextColor3 = Theme.Colors.Star
			s.TextSize = 10
			Util.tween(s, 0.35, { TextSize = 56 }, Enum.EasingStyle.Back)
			task.wait(0.22)
		end
		if not missed then
			Util.tween(self.condFill, 0.6, {
				Size = UDim2.fromScale(pct / 100, 1),
				BackgroundColor3 = if pct >= 80 then Theme.Colors.Success elseif pct >= 40 then Theme.Colors.Warning else Theme.Colors.Danger,
			})
			self.condText.Text = ("%d%%"):format(math.floor(pct + 0.5))
		end
		Util.tween(self.payoutShown, 0.8, { Value = data.cash or 0 })
	end)
	task.delay(AUTO_CLOSE_SECONDS, function()
		if self.token == token then
			self.modal.close()
		end
	end)
end

return ResultPopup
