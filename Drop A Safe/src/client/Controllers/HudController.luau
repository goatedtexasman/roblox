-- The cash plate, the Lucky Minute ticket and toasts.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)

local HudController = {}
local player = Players.LocalPlayer
local TOAST_SECONDS = 3

function HudController.Start()
	local screen = Theme.Screen("Hud", 1)

	-- Looks like the front of a safe: steel, a bolt in each corner and the dial
	local plate = Theme.New("Frame", { Name = "CashPlate", Parent = screen, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0 }, { Theme.Corner(), Theme.Stroke(3, Theme.Ink, true) })
	Theme.New("Frame", { Parent = plate, BackgroundTransparency = 1, Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8) }, { Theme.Corner(2), Theme.Stroke(1.5, Theme.SteelLight, true) })
	local bolts = {}
	for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
		table.insert(bolts, Theme.New("Frame", {
			Name = "Bolt", Parent = plate, BorderSizePixel = 0, BackgroundColor3 = Theme.SteelLight, AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(corner.X, 10 - corner.X * 20, corner.Y, 10 - corner.Y * 20), Size = UDim2.fromOffset(5, 5),
		}, { Theme.Corner(3) }))
	end
	local dial, wheel = Sign.Dial({ Name = "Dial", Parent = plate, AnchorPoint = Vector2.new(0, 0.5) })
	local cash = Theme.Text({ Name = "Cash", Parent = plate, FontFace = Theme.Font, TextColor3 = Theme.Green })
	local income = Theme.Text({ Name = "Income", Parent = plate, TextColor3 = Theme.White })

	-- Fills up as Lucky Minute gets close, then drains while it lasts
	local ticket = Theme.New("Frame", { Name = "Event", Parent = screen, BackgroundColor3 = Theme.Board, BorderSizePixel = 0 }, { Theme.Corner(), Theme.Stroke(2, Theme.Ink, true) })
	local event = Theme.Text({ Name = "Text", Parent = ticket, FontFace = Theme.Font, TextColor3 = Theme.Gold, Position = UDim2.fromOffset(10, 0), Size = UDim2.new(1, -20, 1, -6) })
	local clock = Theme.Text({ Name = "Clock", Parent = ticket, FontFace = Theme.Font, TextXAlignment = Enum.TextXAlignment.Right, Position = UDim2.fromOffset(10, 0), Size = UDim2.new(1, -20, 1, -6) })
	local track = Theme.New("Frame", { Parent = ticket, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, 0), Size = UDim2.new(1, 0, 0, 6) })
	local fill = Theme.New("Frame", { Name = "Fill", Parent = track, BackgroundColor3 = Theme.Gold, BorderSizePixel = 0, Size = UDim2.fromScale(0, 1) })

	local toasts = Theme.New("Frame", { Name = "Toasts", Parent = screen, BackgroundTransparency = 1 })
	local stack = Theme.New("UIListLayout", { Parent = toasts, Padding = UDim.new(0, 5), SortOrder = Enum.SortOrder.LayoutOrder })

	local popStart, popRise, popHeight, toastHeight, maxToasts
	Layout.Bind(function()
		local small = Layout.Small
		plate.Size = if small then UDim2.fromOffset(158, 46) else UDim2.fromOffset(250, 78)
		dial.Position, dial.Size = UDim2.new(0, if small then 9 else 18, 0.5, 0), if small then UDim2.fromOffset(28, 28) else UDim2.fromOffset(48, 48)
		cash.Position, cash.Size, cash.TextSize = UDim2.fromOffset(if small then 45 else 80, if small then 4 else 9), UDim2.new(1, -60, 0, if small then 24 else 38), if small then 26 else 46
		income.Position, income.Size, income.TextSize = UDim2.fromOffset(if small then 45 else 80, if small then 27 else 47), UDim2.new(1, -60, 0, if small then 13 else 20), if small then 12 else 17
		for _, bolt in bolts do
			bolt.Visible = not small
		end
		event.TextSize, clock.TextSize = if small then 14 else 21, if small then 14 else 21
		toastHeight, maxToasts = if small then 22 else 32, if small then 3 else 4
		-- Toasts pile up from the cash plate, past UPGRADES and SHOP (Shop/SideButtons): downwards on phones and tablets, upwards on desktop
		stack.VerticalAlignment = if small or Layout.Touch then Enum.VerticalAlignment.Top else Enum.VerticalAlignment.Bottom
		if small then
			-- Phones: everything along the top, the thumbs keep both bottom corners
			plate.AnchorPoint, plate.Position = Vector2.zero, UDim2.fromOffset(12, 4)
			ticket.AnchorPoint, ticket.Position, ticket.Size = Vector2.new(1, 0), UDim2.new(1, -12, 0, 6), UDim2.fromOffset(126, 24)
			toasts.AnchorPoint, toasts.Position, toasts.Size = Vector2.zero, UDim2.fromOffset(12, 108), UDim2.fromOffset(320, 84)
			popStart, popRise, popHeight = UDim2.fromOffset(176, 14), -10, 24
		elseif Layout.Touch then
			-- Tablets: chat is top left, the thumbstick bottom left
			plate.AnchorPoint, plate.Position = Vector2.zero, UDim2.new(0, 18, 0.36, 0)
			ticket.AnchorPoint, ticket.Position, ticket.Size = Vector2.new(1, 0), UDim2.new(1, -16, 0.45, 0), UDim2.fromOffset(190, 36)
			toasts.AnchorPoint, toasts.Position, toasts.Size = Vector2.zero, UDim2.new(0, 18, 0.36, 156), UDim2.fromOffset(500, 150)
			popStart, popRise, popHeight = UDim2.new(0, 24, 0.36, -40), -26, 34
		else
			plate.AnchorPoint, plate.Position = Vector2.new(0, 1), UDim2.new(0, 18, 1, -18)
			ticket.AnchorPoint, ticket.Position, ticket.Size = Vector2.new(1, 1), UDim2.new(1, -18, 1, -18), UDim2.fromOffset(200, 40)
			toasts.AnchorPoint, toasts.Position, toasts.Size = Vector2.new(0, 1), UDim2.new(0, 18, 1, -108), UDim2.fromOffset(600, 150)
			popStart, popRise, popHeight = UDim2.new(0, 280, 1, -74), -30, 38
		end
	end)

	-- The number rolls up to its new value instead of jumping
	local shown = Instance.new("NumberValue")
	shown.Changed:Connect(function(value)
		cash.Text = Format.Cash(value)
	end)
	cash.Text = Format.Cash(0)

	-- Sales and bonuses spin the dial and show the amount. Income just ticks up.
	local lastPop
	local function pop(amount)
		if lastPop then
			lastPop:Destroy()
		end
		local label = Theme.Label({
			Name = "Pop", Parent = screen, Text = "+" .. Format.Cash(amount), TextColor3 = Theme.Gold,
			TextXAlignment = Enum.TextXAlignment.Left, Position = popStart, Size = UDim2.fromOffset(200, popHeight),
		})
		lastPop = label
		TweenService:Create(label, TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = popStart + UDim2.fromOffset(0, popRise) }):Play()
		TweenService:Create(wheel, TweenInfo.new(0.7, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), { Rotation = wheel.Rotation + 210 }):Play()
		task.delay(0.8, function()
			if label.Parent then
				Theme.FadeAway(label, 0.35)
			end
		end)
	end

	local known -- nil until the server has loaded our data
	local function cashChanged()
		local now = player:GetAttribute("Cash")
		if not now then
			return
		end
		local before = known
		known = now
		if not before then
			shown.Value = now
			return
		end
		TweenService:Create(shown, TweenInfo.new(0.35), { Value = now }):Play()
		local gained = now - before
		-- Anything clearly more than one second of income is a sale or a bonus
		if gained > (player:GetAttribute("Income") or 0) * 1.5 + 1 then
			pop(gained)
		end
	end
	local function incomeChanged()
		local boost = math.ceil(player:GetAttribute("CashBoost") or 0)
		income.Text = "+" .. Format.Cash(player:GetAttribute("Income") or 0) .. "/s" .. (if boost > 0 then string.format("   2x %d:%02d", boost // 60, boost % 60) else "")
		income.TextColor3 = if boost > 0 then Theme.Gold else Theme.White
	end
	player:GetAttributeChangedSignal("Cash"):Connect(cashChanged)
	player:GetAttributeChangedSignal("Income"):Connect(incomeChanged)
	player:GetAttributeChangedSignal("CashBoost"):Connect(incomeChanged)
	cashChanged()
	incomeChanged()

	local count = 0
	local live = {}
	Remotes.Toast.OnClientEvent:Connect(function(text, color)
		-- LuckyController has its own banner for this one
		if type(text) ~= "string" or text:find("^LUCKY MINUTE!") then
			return
		end
		count += 1
		-- The holder is what the list places, so the slip inside it can slide
		local holder = Theme.New("Frame", { Name = "Toast", Parent = toasts, LayoutOrder = count, BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, toastHeight) })
		local slip = Theme.New("Frame", {
			Name = "Slip", Parent = holder, BackgroundColor3 = Theme.Board, BorderSizePixel = 0, AutomaticSize = Enum.AutomaticSize.X,
			Position = UDim2.fromOffset(-420, 0), Size = UDim2.fromScale(0, 1),
		})
		Theme.New("Frame", { Name = "Bar", Parent = slip, BackgroundColor3 = color or Theme.White, BorderSizePixel = 0, Size = UDim2.new(0, 6, 1, 0) })
		Theme.Text({
			Name = "Text", Parent = slip, Text = text, TextSize = if Layout.Small then 13 else 18, AutomaticSize = Enum.AutomaticSize.X, Position = UDim2.fromOffset(6, 0), Size = UDim2.fromScale(0, 1),
		})
		Theme.New("UIPadding", { Parent = slip.Text, PaddingLeft = UDim.new(0, 9), PaddingRight = UDim.new(0, 12) })
		TweenService:Create(slip, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.new() }):Play()
		table.insert(live, holder)
		while #live > maxToasts do
			table.remove(live, 1):Destroy()
		end
		task.wait(TOAST_SECONDS)
		local index = table.find(live, holder)
		if index then
			table.remove(live, index)
			TweenService:Create(slip, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromOffset(-620, 0) }):Play()
			task.wait(0.2)
			holder:Destroy()
		end
	end)

	while true do
		local now = workspace:GetServerTimeNow()
		local ends = workspace:GetAttribute("LuckyEndsAt")
		local nextAt = workspace:GetAttribute("NextLuckyAt")
		local lucky = ends ~= nil and ends > now
		ticket.Visible = lucky or nextAt ~= nil
		if lucky then
			event.Text = string.format("%gx LUCK", workspace:GetAttribute("LuckMultiplier") or 2)
			clock.Text = math.ceil(ends - now) .. "s"
			fill.Size = UDim2.fromScale(math.clamp((ends - now) / Game.LuckySeconds, 0, 1), 1)
		elseif nextAt then
			local left = math.max(0, math.floor(nextAt - now))
			event.Text = "LUCKY MINUTE"
			clock.Text = string.format("%d:%02d", left // 60, left % 60)
			fill.Size = UDim2.fromScale(1 - math.clamp(left / Game.LuckyEvery, 0, 1), 1)
		end
		task.wait(0.5)
	end
end

return HudController
