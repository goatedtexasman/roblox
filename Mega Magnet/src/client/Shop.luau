-- The upgrade board and the line that says what to save for next
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Upgrades = require(ReplicatedStorage.Shared.Upgrades)
local Stats = require(ReplicatedStorage.Shared.Stats)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local me = Players.LocalPlayer
local Shop = { levels = {} }

local gui = Instance.new("ScreenGui")
gui.Name = "Shop"
gui.ResetOnSpawn = false
gui.Parent = me:WaitForChild("PlayerGui")

local function make(class, props, parent)
	local made = Instance.new(class)
	for key, value in props do
		made[key] = value
	end
	made.Parent = parent
	return made
end

local function label(class, props, parent)
	-- A Frame has no text properties, and setting one stops the script
	if class ~= "Frame" then
		props.Font = props.Font or Enum.Font.GothamBold
		props.TextColor3 = props.TextColor3 or Color3.new(1, 1, 1)
	end
	props.BorderSizePixel = 0
	local made = make(class, props, parent)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, made)
	return made
end

local open = label("TextButton", {
	Position = UDim2.new(0, 12, 0.3, 0), Size = UDim2.fromOffset(130, 46),
	BackgroundColor3 = Color3.fromRGB(70, 70, 80), Text = "UPGRADES", TextSize = 18,
}, gui)

local goal = label("TextLabel", {
	Position = UDim2.new(0.5, 0, 0, 66), Size = UDim2.fromOffset(360, 22), AnchorPoint = Vector2.new(0.5, 0),
	BackgroundTransparency = 1, Text = "", TextSize = 16, TextStrokeTransparency = 0,
}, gui)

local board = label("Frame", {
	Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(380, 340), AnchorPoint = Vector2.new(0.5, 0.5),
	BackgroundColor3 = Color3.fromRGB(35, 35, 45), Visible = false,
}, gui)
-- Shrinks to fit a phone
local scale = make("UIScale", {}, board)

local close = label("TextButton", {
	Position = UDim2.new(1, -6, 0, 6), Size = UDim2.fromOffset(34, 34), AnchorPoint = Vector2.new(1, 0),
	BackgroundColor3 = Color3.fromRGB(220, 70, 60), Text = "X", TextSize = 18,
}, board)
label("TextLabel", {
	Position = UDim2.fromOffset(12, 6), Size = UDim2.fromOffset(200, 34), BackgroundTransparency = 1,
	Text = "UPGRADES", TextSize = 22, TextXAlignment = Enum.TextXAlignment.Left,
}, board)

local rows = {}
for i, upgrade in Upgrades do
	local row = label("Frame", {
		Position = UDim2.fromOffset(10, 48 + (i - 1) * 57), Size = UDim2.fromOffset(360, 52),
		BackgroundColor3 = Color3.fromRGB(55, 55, 68),
	}, board)
	local name = label("TextLabel", {
		Position = UDim2.fromOffset(10, 6), Size = UDim2.fromOffset(235, 20), BackgroundTransparency = 1,
		TextSize = 17, TextXAlignment = Enum.TextXAlignment.Left,
	}, row)
	label("TextLabel", {
		Position = UDim2.fromOffset(10, 28), Size = UDim2.fromOffset(235, 18), BackgroundTransparency = 1,
		Text = upgrade.about, TextSize = 13, Font = Enum.Font.Gotham, TextXAlignment = Enum.TextXAlignment.Left,
	}, row)
	local buy = label("TextButton", {
		Position = UDim2.new(1, -8, 0.5, 0), Size = UDim2.fromOffset(96, 38), AnchorPoint = Vector2.new(1, 0.5),
		TextSize = 17,
	}, row)
	buy.Activated:Connect(function()
		Remotes.Buy:FireServer(upgrade.id)
	end)
	rows[i] = { name = name, buy = buy }
end

local function cash()
	local stats = me:FindFirstChild("leaderstats")
	return stats and stats.Cash.Value or 0
end

local function refresh()
	local have = cash()
	local nextName, nextCost, ready = nil, math.huge, false
	for i, upgrade in Upgrades do
		local level = Shop.levels[upgrade.id] or 0
		local cost = Stats.cost(upgrade, level)
		rows[i].name.Text = `{upgrade.name}  Lv {level}/{upgrade.max}`
		rows[i].buy.Text = cost and `${cost}` or "MAX"
		rows[i].buy.BackgroundColor3 = cost and have >= cost and Color3.fromRGB(60, 170, 80) or Color3.fromRGB(100, 100, 110)
		if cost and cost < nextCost then
			nextName, nextCost = `{upgrade.name} Lv {level + 1}`, cost
		end
		ready = ready or (cost ~= nil and have >= cost)
	end
	open.BackgroundColor3 = ready and Color3.fromRGB(60, 170, 80) or Color3.fromRGB(70, 70, 80)
	open.Text = ready and "UPGRADE!" or "UPGRADES"
	if ready then
		goal.Text = `Cash ${have}. You can upgrade!`
	elseif nextName then
		goal.Text = `Cash ${have}. Next: {nextName} at ${nextCost}`
	else
		goal.Text = `Cash ${have}`
	end
end

local function toggle()
	local view = workspace.CurrentCamera.ViewportSize
	scale.Scale = math.min(1, (view.Y - 20) / 340, (view.X - 20) / 380)
	board.Visible = not board.Visible
end
open.Activated:Connect(toggle)
close.Activated:Connect(toggle)
UserInputService.InputBegan:Connect(function(input, typing)
	if not typing and (input.KeyCode == Enum.KeyCode.G or input.KeyCode == Enum.KeyCode.ButtonY) then
		toggle()
	end
end)

Remotes.Levels.OnClientEvent:Connect(function(levels)
	Shop.levels = levels
	refresh()
	if not Shop.watching then
		Shop.watching = true
		me:WaitForChild("leaderstats").Cash.Changed:Connect(refresh)
		refresh()
	end
end)

refresh()
return Shop
