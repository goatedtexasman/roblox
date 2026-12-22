-- Cash, income, the event timer and toasts.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local HudController = {}
local player = Players.LocalPlayer

function HudController.Start()
	local screen = Theme.Screen("Hud", 1)
	local cash = Theme.Label({ Name = "Cash", Parent = screen, TextColor3 = Theme.Green, TextXAlignment = Enum.TextXAlignment.Left })
	local cashScale = Theme.New("UIScale", { Parent = cash })
	local income = Theme.Label({ Name = "Income", Parent = screen, TextXAlignment = Enum.TextXAlignment.Left })
	local event = Theme.Label({ Name = "Event", Parent = screen, TextColor3 = Theme.Gold, TextXAlignment = Enum.TextXAlignment.Right })
	local toasts = Theme.New("Frame", { Name = "Toasts", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0) }, {
		Theme.New("UIListLayout", { HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }),
	})

	local popStart, popRise, popHeight, toastHeight, maxToasts
	Layout.Bind(function()
		if Layout.Small then
			-- Phones: everything along the top, the thumbs keep both bottom corners
			cash.AnchorPoint, cash.Position, cash.Size = Vector2.zero, UDim2.fromOffset(12, 4), UDim2.fromOffset(150, 30)
			income.AnchorPoint, income.Position, income.Size = Vector2.zero, UDim2.fromOffset(12, 34), UDim2.fromOffset(150, 18)
			event.AnchorPoint, event.Position, event.Size = Vector2.new(1, 0), UDim2.new(1, -12, 0, 48), UDim2.fromOffset(170, 18)
			toasts.Position, toasts.Size = UDim2.new(0.5, 0, 0, 32), UDim2.new(1, -350, 0, 80)
			popStart, popRise, popHeight = UDim2.fromOffset(12, 54), 16, 20
			toastHeight, maxToasts = 21, 3
		elseif Layout.Touch then
			-- Tablets: chat is top left, the thumbstick bottom left
			cash.AnchorPoint, cash.Position, cash.Size = Vector2.zero, UDim2.new(0, 18, 0.45, 0), UDim2.fromOffset(240, 44)
			income.AnchorPoint, income.Position, income.Size = Vector2.zero, UDim2.new(0, 18, 0.45, 44), UDim2.fromOffset(240, 24)
			event.AnchorPoint, event.Position, event.Size = Vector2.new(1, 0), UDim2.new(1, -16, 0.45, 60), UDim2.fromOffset(240, 24)
			toasts.Position, toasts.Size = UDim2.new(0.5, 0, 0, 110), UDim2.new(0.8, 0, 0, 200)
			popStart, popRise, popHeight = UDim2.new(0, 18, 0.45, -32), -26, 30
			toastHeight, maxToasts = 30, 4
		else
			cash.AnchorPoint, cash.Position, cash.Size = Vector2.new(0, 1), UDim2.new(0, 18, 1, -44), UDim2.fromOffset(260, 48)
			income.AnchorPoint, income.Position, income.Size = Vector2.new(0, 1), UDim2.new(0, 18, 1, -18), UDim2.fromOffset(260, 24)
			event.AnchorPoint, event.Position, event.Size = Vector2.new(1, 1), UDim2.new(1, -18, 1, -18), UDim2.fromOffset(300, 28)
			toasts.Position, toasts.Size = UDim2.new(0.5, 0, 0, 110), UDim2.new(0.8, 0, 0, 200)
			popStart, popRise, popHeight = UDim2.new(0, 18, 1, -126), -30, 32
			toastHeight, maxToasts = 30, 5
		end
	end)

	-- The number rolls up to its new value instead of jumping
	local shown = Instance.new("NumberValue")
	shown.Changed:Connect(function(value)
		cash.Text = Format.Cash(value)
	end)
	cash.Text = Format.Cash(0)

	local lastPop
	local function pop(amount, big)
		if lastPop then
			lastPop:Destroy()
		end
		local label = Theme.Label({
			Name = "Pop", Parent = screen, Text = "+" .. Format.Cash(amount), TextColor3 = if big then Theme.Gold else Theme.Green,
			TextXAlignment = Enum.TextXAlignment.Left, Position = popStart, Size = UDim2.fromOffset(200, if big then popHeight * 1.2 else popHeight * 0.75),
		})
		lastPop = label
		TweenService:Create(label, TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = popStart + UDim2.fromOffset(0, popRise) }):Play()
		cashScale.Scale = if big then 1.3 else 1.06
		TweenService:Create(cashScale, TweenInfo.new(0.35, Enum.EasingStyle.Back), { Scale = 1 }):Play()
		if big then
			Sounds.Chime(3, 0.9)
		end
		task.delay(if big then 0.8 else 0.45, function()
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
		if gained > 0 then
			-- Anything clearly more than one second of income is a sale or a bonus
			pop(gained, gained > (player:GetAttribute("Income") or 0) * 1.5 + 1)
		end
	end
	local function incomeChanged()
		income.Text = "+" .. Format.Cash(player:GetAttribute("Income") or 0) .. "/s"
	end
	player:GetAttributeChangedSignal("Cash"):Connect(cashChanged)
	player:GetAttributeChangedSignal("Income"):Connect(incomeChanged)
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
		local label = Theme.Label({ Parent = toasts, LayoutOrder = count, Size = UDim2.new(1, 0, 0, toastHeight), Text = text, TextColor3 = color or Theme.White })
		table.insert(live, label)
		while #live > maxToasts do
			table.remove(live, 1):Destroy()
		end
		task.wait(3)
		local index = table.find(live, label)
		if index then
			table.remove(live, index)
			Theme.FadeAway(label, 0.4)
		end
	end)

	while true do
		local now = workspace:GetServerTimeNow()
		local ends = workspace:GetAttribute("LuckyEndsAt")
		local nextAt = workspace:GetAttribute("NextLuckyAt")
		if ends and ends > now then
			event.Text = string.format("LUCKY MINUTE! %gx luck: %ds", workspace:GetAttribute("LuckMultiplier") or 2, math.ceil(ends - now))
		elseif nextAt then
			local left = math.max(0, math.floor(nextAt - now))
			event.Text = string.format("Lucky Minute in %d:%02d", left // 60, left % 60)
		end
		task.wait(0.5)
	end
end

return HudController
