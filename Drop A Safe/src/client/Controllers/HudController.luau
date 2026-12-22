-- Cash, income, the event timer and toasts.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)

local HudController = {}
local player = Players.LocalPlayer

function HudController.Start()
	local screen = Theme.Screen("Hud", 1)
	local cash = Theme.Label({
		Name = "Cash", Parent = screen, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 18, 1, -44), Size = UDim2.fromOffset(260, 48),
		TextColor3 = Theme.Green, TextXAlignment = Enum.TextXAlignment.Left,
	})
	local income = Theme.Label({
		Name = "Income", Parent = screen, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 18, 1, -18), Size = UDim2.fromOffset(260, 24),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	local event = Theme.Label({
		Name = "Event", Parent = screen, AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -18, 1, -18), Size = UDim2.fromOffset(300, 28),
		TextColor3 = Theme.Gold, TextXAlignment = Enum.TextXAlignment.Right,
	})
	local toasts = Theme.New("Frame", {
		Name = "Toasts", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 110), Size = UDim2.new(0.8, 0, 0, 200),
	}, { Theme.New("UIListLayout", { HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }) })

	local function refresh()
		cash.Text = Format.Cash(player:GetAttribute("Cash") or 0)
		income.Text = "+" .. Format.Cash(player:GetAttribute("Income") or 0) .. "/s"
	end
	player:GetAttributeChangedSignal("Cash"):Connect(refresh)
	player:GetAttributeChangedSignal("Income"):Connect(refresh)
	refresh()

	local count = 0
	Remotes.Toast.OnClientEvent:Connect(function(text, color)
		count += 1
		local label = Theme.Label({ Parent = toasts, LayoutOrder = count, Size = UDim2.new(1, 0, 0, 30), Text = text, TextColor3 = color or Theme.White })
		task.wait(3)
		local fade = TweenInfo.new(0.4)
		TweenService:Create(label, fade, { TextTransparency = 1 }):Play()
		TweenService:Create(label:FindFirstChildOfClass("UIStroke"), fade, { Transparency = 1 }):Play()
		task.wait(0.4)
		label:Destroy()
	end)

	while true do
		local now = workspace:GetServerTimeNow()
		local ends = workspace:GetAttribute("LuckyEndsAt")
		local nextAt = workspace:GetAttribute("NextLuckyAt")
		if ends and ends > now then
			event.Text = string.format("LUCKY MINUTE! 2x luck: %ds", ends - now)
		elseif nextAt then
			local left = math.max(0, nextAt - now)
			event.Text = string.format("Lucky Minute in %d:%02d", left // 60, left % 60)
		end
		task.wait(0.5)
	end
end

return HudController
