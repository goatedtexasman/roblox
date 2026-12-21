--!nonstrict
-- HUD screen: company wallet (Cash), the player's own Stars, menu buttons and toasts.
-- ScreenGui name: "HUD" (from the design doc).

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local Company = require(script.Parent.Company)

local HUD = {}
HUD.__index = HUD

local function makePill(parent: Instance, name: string, iconText: string, iconColor: Color3, order: number)
	local pill = Util.create("Frame", {
		Name = name,
		BackgroundColor3 = Theme.Colors.Panel,
		Size = UDim2.fromOffset(176, 46),
		LayoutOrder = order,
		Parent = parent,
	}, { Util.corner(UDim.new(1, 0)), Util.stroke(3) })
	Util.create("Frame", {
		Name = "Icon",
		BackgroundColor3 = iconColor,
		Position = UDim2.fromOffset(4, 4),
		Size = UDim2.fromOffset(38, 38),
		Parent = pill,
	}, {
		Util.corner(UDim.new(1, 0)),
		Util.stroke(2),
		Util.label({ Text = iconText, TextSize = 24, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.fromScale(1, 1) }),
	})
	local amount = Util.label({
		Name = "Amount",
		Text = "0",
		TextSize = 24,
		Position = UDim2.fromOffset(50, 0),
		Size = UDim2.new(1, -58, 1, 0),
		TextScaled = false,
		TextTruncate = Enum.TextTruncate.AtEnd,
		Parent = pill,
	})
	return pill, amount
end

function HUD.new()
	local self = setmetatable({}, HUD)
	local gui = Util.screenGui("HUD", 1)
	self.gui = gui

	-- Top-left stack: company wallet + stars --------------------------------
	local stack = Util.create("Frame", {
		Name = "Wallet",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(12, 8),
		Size = UDim2.fromOffset(200, 140),
		Parent = gui,
	}, { Util.list(Enum.FillDirection.Vertical, 6) })
	Util.autoScale(stack)

	self.companyLabel = Util.label({
		Name = "CompanyName",
		Text = Company.getName(),
		TextSize = 14,
		Font = Theme.FontBody,
		TextColor3 = Theme.Colors.TextDim,
		Size = UDim2.new(1, 0, 0, 16),
		LayoutOrder = 0,
		Parent = stack,
	})
	local cashPill, cashAmount = makePill(stack, "Cash", "$", Theme.Colors.Cash, 1)
	local starPill, starAmount = makePill(stack, "Stars", "★", Theme.Colors.Star, 2)
	self.cashPill, self.cashAmount = cashPill, cashAmount
	self.starPill, self.starAmount = starPill, starAmount

	-- Animated counters (tween a NumberValue, render its value)
	self.cashShown = Util.create("NumberValue", { Value = 0 })
	self.cashShown.Changed:Connect(function(v)
		cashAmount.Text = Util.formatCash(v)
	end)
	self.starShown = Util.create("NumberValue", { Value = 0 })
	self.starShown.Changed:Connect(function(v)
		starAmount.Text = Util.commas(v)
	end)
	self.cashTarget = 0
	self.starTarget = 0

	-- Guests in someone else's crew also see their own company's wallet (Paychecks land there).
	self.ownLabel = Util.label({
		Name = "OwnWallet",
		Text = "",
		TextSize = 14,
		Font = Theme.FontBody,
		TextColor3 = Theme.Colors.Cash,
		Size = UDim2.new(1, 0, 0, 16),
		LayoutOrder = 3,
		Visible = false,
		Parent = stack,
	})

	local function refreshWallet()
		local crew = Company.crewSize()
		self.companyLabel.Text = Company.getName() .. (if crew > 1 then ("  ·  crew of %d"):format(crew) else "")
		self:_setCounter("cash", Company.getCash())
		self.ownLabel.Visible = not Company.isHost()
		self.ownLabel.Text = "Your own company: " .. Util.formatCash(Company.getOwnCash())
	end
	Company.onCashChanged(refreshWallet)
	game:GetService("Players").LocalPlayer:GetAttributeChangedSignal("CrewSize"):Connect(refreshWallet)
	task.spawn(function()
		local stars = Util.waitForStat("Stars")
		local function upd()
			self:_setCounter("stars", (stars :: any).Value)
		end
		stars.Changed:Connect(upd)
		upd()
	end)

	-- Zone progress: company Stars toward the next zone (ZoneService attributes) ----
	stack.Size = UDim2.fromOffset(200, 196)
	local zoneBox = Util.create("Frame", {
		Name = "ZoneProgress",
		BackgroundColor3 = Theme.Colors.Panel,
		Size = UDim2.new(1, 0, 0, 42),
		LayoutOrder = 4,
		Parent = stack,
	}, { Util.corner(UDim.new(0, 10)), Util.stroke(2), Util.padding(5) })
	self.zoneLabel = Util.label({ Text = "", TextSize = 13, Size = UDim2.new(1, 0, 0, 15), Parent = zoneBox })
	local zoneBar = Util.create("Frame", {
		BackgroundColor3 = Theme.Colors.PanelDark,
		Position = UDim2.fromOffset(0, 19),
		Size = UDim2.new(1, 0, 0, 12),
		Parent = zoneBox,
	}, { Util.corner(UDim.new(1, 0)) })
	self.zoneFill = Util.create("Frame", { BackgroundColor3 = Theme.Colors.Star, Size = UDim2.fromScale(0, 1), Parent = zoneBar }, { Util.corner(UDim.new(1, 0)) })
	local lp = game:GetService("Players").LocalPlayer
	local function refreshZone()
		local nextZone = lp:GetAttribute("NextZone")
		local stars = lp:GetAttribute("CompanyStars") or 0
		if type(nextZone) ~= "number" or nextZone <= 0 then
			self.zoneLabel.Text = "All zones open!"
			self.zoneFill.Size = UDim2.fromScale(1, 1)
			return
		end
		local need = lp:GetAttribute("NextZoneStars") or 1
		local name = lp:GetAttribute("NextZoneName") or ("Zone " .. nextZone)
		local needs = lp:GetAttribute("NextZoneNeeds")
		if stars >= need and type(needs) == "string" and needs ~= "" then
			self.zoneLabel.Text = ("🔒 %s: buy a %s"):format(name, needs)
		else
			self.zoneLabel.Text = ("🔒 %s  ★ %d/%d"):format(name, math.min(stars, need), need)
		end
		Util.tween(self.zoneFill, 0.4, { Size = UDim2.fromScale(math.clamp(stars / math.max(need, 1), 0, 1), 1) })
	end
	for _, a in { "NextZone", "NextZoneStars", "NextZoneName", "NextZoneNeeds", "CompanyStars" } do
		lp:GetAttributeChangedSignal(a):Connect(refreshZone)
	end
	refreshZone()

	-- Left-middle menu buttons ----------------------------------------------
	local menu = Util.create("Frame", {
		Name = "Menu",
		BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 12, 0.5, 0),
		Size = UDim2.fromOffset(72, 230),
		Parent = gui,
	}, { Util.list(Enum.FillDirection.Vertical, 10) })
	Util.autoScale(menu)
	self.menu = menu
	self.menuButtons = {}

	-- Toasts (top-center, under the order card) ------------------------------
	local toasts = Util.create("Frame", {
		Name = "Toasts",
		BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.55),
		Size = UDim2.fromOffset(420, 200),
		Parent = gui,
	}, { Util.list(Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Center) })
	Util.autoScale(toasts)
	self.toasts = toasts
	self.toastCount = 0

	Remotes.on(Remotes.Names.Notify, function(text, kind)
		self:toast(tostring(text), Remotes.toastKind(kind))
	end)

	return self
end

-- Adds a square menu button on the left edge, e.g. Upgrades, Shop.
function HUD:addMenuButton(name: string, icon: string, caption: string, color: Color3, onClick: () -> ())
	local btn = Util.button({
		Name = name,
		Text = "",
		BackgroundColor3 = color,
		Size = UDim2.fromOffset(68, 68),
		LayoutOrder = #self.menuButtons + 1,
	}, onClick)
	Util.label({ Text = icon, TextSize = 30, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 44), Position = UDim2.fromOffset(0, 2), Parent = btn })
	Util.label({ Text = caption, TextSize = 13, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 18), Position = UDim2.new(0, 0, 1, -22), Parent = btn })
	btn.Parent = self.menu
	table.insert(self.menuButtons, btn)
	return btn
end

function HUD:_setCounter(which: string, value: number)
	local shown = if which == "cash" then self.cashShown else self.starShown
	local old = if which == "cash" then self.cashTarget else self.starTarget
	if which == "cash" then
		self.cashTarget = value
	else
		self.starTarget = value
	end
	local pill = if which == "cash" then self.cashPill else self.starPill
	if value > old and old > 0 then
		local diff = value - old
		self:_floater(pill, if which == "cash" then "+" .. Util.formatCash(diff) else "+" .. Util.commas(diff) .. " ★", if which == "cash" then Theme.Colors.Cash else Theme.Colors.Star)
	end
	if old == 0 and shown.Value == 0 then
		shown.Value = value -- first load: no count-up
	else
		Util.tween(shown, 0.6, { Value = value })
	end
end

function HUD:_floater(pill: GuiObject, text: string, color: Color3)
	local f = Util.label({
		Text = text,
		TextSize = 22,
		TextColor3 = color,
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(1, 8, 0.5, 0),
		Size = UDim2.fromOffset(120, 24),
		Parent = pill,
	})
	Util.tween(f, 1.1, { Position = UDim2.new(1, 8, 0.5, -26), TextTransparency = 1 })
	local s = f:FindFirstChildOfClass("UIStroke")
	if s then
		Util.tween(s, 1.1, { Transparency = 1 })
	end
	task.delay(1.2, function()
		f:Destroy()
	end)
end

-- Short message in the middle of the screen. kind: "info" | "success" | "error"
function HUD:toast(text: string, kind: string?)
	local color = if kind == "success" then Theme.Colors.Success elseif kind == "error" then Theme.Colors.Danger else Theme.Colors.Secondary
	self.toastCount += 1
	local t = Util.create("Frame", {
		Name = "Toast",
		BackgroundColor3 = color,
		Size = UDim2.fromOffset(380, 40),
		LayoutOrder = self.toastCount,
		Parent = self.toasts,
	}, { Util.corner(UDim.new(0, 12)), Util.stroke(3) })
	local lbl = Util.label({
		Text = text,
		TextSize = 18,
		TextXAlignment = Enum.TextXAlignment.Center,
		TextWrapped = true,
		Size = UDim2.new(1, -16, 1, 0),
		Position = UDim2.fromOffset(8, 0),
		Parent = t,
	})
	if #self.toasts:GetChildren() > 5 then
		-- drop the oldest toast if they pile up
		local oldest, oldestOrder = nil, math.huge
		for _, c in self.toasts:GetChildren() do
			if c:IsA("Frame") and c.LayoutOrder < oldestOrder then
				oldest, oldestOrder = c, c.LayoutOrder
			end
		end
		if oldest then
			oldest:Destroy()
		end
	end
	task.delay(2.6, function()
		if t.Parent then
			Util.tween(t, 0.4, { BackgroundTransparency = 1 })
			Util.tween(lbl, 0.4, { TextTransparency = 1 })
			for _, s in t:GetDescendants() do
				if s:IsA("UIStroke") then
					Util.tween(s, 0.4, { Transparency = 1 })
				end
			end
			task.wait(0.45)
			t:Destroy()
		end
	end)
end

return HUD
