--[[
	DevHUD - throwaway debug UI so the loop is testable before the real UI.
	Disabled when Config.ShowDevHUD is false. Uses only the public contract
	(attributes + remotes), so it doubles as a usage example for the UI team.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
if not Config.ShowDevHUD then
	return
end
local LaunchMath = require(Shared:WaitForChild("LaunchMath"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local player = Players.LocalPlayer

local gui = Instance.new("ScreenGui")
gui.Name = "DevHUD"
gui.ResetOnSpawn = false
gui.Parent = player:WaitForChild("PlayerGui")

local function label(pos: UDim2, size: UDim2, text: string?): TextLabel
	local l = Instance.new("TextLabel")
	l.Position = pos
	l.Size = size
	l.BackgroundColor3 = Color3.new(0, 0, 0)
	l.BackgroundTransparency = 0.4
	l.TextColor3 = Color3.new(1, 1, 1)
	l.Font = Enum.Font.GothamMedium
	l.TextSize = 14
	l.TextXAlignment = Enum.TextXAlignment.Left
	l.TextWrapped = true
	l.Text = text or ""
	l.Parent = gui
	return l
end

local function button(parent: Instance, text: string, onClick: () -> ()): TextButton
	local b = Instance.new("TextButton")
	b.Size = UDim2.new(1, 0, 0, 28)
	b.BackgroundColor3 = Color3.fromRGB(40, 90, 160)
	b.TextColor3 = Color3.new(1, 1, 1)
	b.Font = Enum.Font.GothamMedium
	b.TextSize = 13
	b.Text = text
	b.Parent = parent
	b.Activated:Connect(onClick)
	return b
end

local stats = label(UDim2.fromOffset(10, 10), UDim2.fromOffset(260, 70))
local orderLabel = label(UDim2.fromOffset(10, 85), UDim2.fromOffset(260, 80))
local launcherLabel = label(UDim2.fromOffset(10, 170), UDim2.fromOffset(260, 50))
local toast = label(UDim2.new(0.5, -200, 0, 10), UDim2.fromOffset(400, 60))
toast.TextXAlignment = Enum.TextXAlignment.Center
toast.Visible = false

local meterBack = Instance.new("Frame")
meterBack.Position = UDim2.new(0.5, -150, 1, -70)
meterBack.Size = UDim2.fromOffset(300, 20)
meterBack.BackgroundColor3 = Color3.fromRGB(30, 30, 30)
meterBack.Visible = false
meterBack.Parent = gui
local meterFill = Instance.new("Frame")
meterFill.BackgroundColor3 = Color3.fromRGB(255, 190, 60)
meterFill.Size = UDim2.fromScale(0, 1)
meterFill.Parent = meterBack

local panel = Instance.new("Frame")
panel.Position = UDim2.new(1, -230, 0, 10)
panel.Size = UDim2.fromOffset(220, 360)
panel.BackgroundTransparency = 1
panel.Parent = gui
local layout = Instance.new("UIListLayout")
layout.Padding = UDim.new(0, 4)
layout.Parent = panel

local offerButtons: { TextButton } = {}

local function showToast(text: string, kind: string?)
	toast.Text = text
	toast.BackgroundColor3 = if kind == "good" then Color3.fromRGB(30, 110, 50) elseif kind == "bad" then Color3.fromRGB(130, 30, 30) else Color3.new(0, 0, 0)
	toast.Visible = true
	local stamp = os.clock()
	toast:SetAttribute("Stamp", stamp)
	task.delay(3, function()
		if toast:GetAttribute("Stamp") == stamp then
			toast.Visible = false
		end
	end)
end

local function refreshStats()
	local lines = {
		`Cash ${player:GetAttribute("Cash") or 0}   Stars {player:GetAttribute("Stars") or 0}`,
		`Company wallet ${player:GetAttribute("CompanyCash") or 0}   Crew {player:GetAttribute("CrewSize") or 1}`,
		`Power {player:GetAttribute("Upgrade_Power") or 0}  Aim {player:GetAttribute("Upgrade_AimAssist") or 0}  Wrap {player:GetAttribute("Upgrade_BubbleWrap") or 0}  Reload {player:GetAttribute("Upgrade_Reload") or 0}`,
	}
	stats.Text = table.concat(lines, "\n")
end
player.AttributeChanged:Connect(refreshStats)
refreshStats()

-- Upgrades
for id, def in Config.Upgrades do
	button(panel, `Buy {def.DisplayName}`, function()
		Remotes.Get("BuyUpgrade"):FireServer(id)
	end)
end
button(panel, "Buy Cannon ($1,500)", function()
	Remotes.Get("BuyUpgrade"):FireServer("Cannon")
end)
button(panel, "Drop current order", function()
	Remotes.Get("AcceptOrder"):FireServer(nil)
end)

Remotes.Get("OrdersUpdated").OnClientEvent:Connect(function(state)
	for _, b in offerButtons do
		b:Destroy()
	end
	table.clear(offerButtons)
	local a = state.Active
	if a then
		orderLabel.Text = `ORDER: {a.PackageName} -> {a.DestinationName} ({a.ZoneName})\n~${a.EstimatedPay}  Integrity {a.Integrity}  Attempts {a.Attempts}` .. (if a.Rule then `\nRule: {a.Rule}` else "")
	else
		orderLabel.Text = "No order. Use the Order Board."
		for _, o in state.Offers do
			table.insert(offerButtons, button(panel, `Take: {o.PackageName} -> {o.DestinationName} ~${o.EstimatedPay}`, function()
				Remotes.Get("AcceptOrder"):FireServer(o.Id)
			end))
		end
	end
end)

Remotes.Get("DeliveryResolved").OnClientEvent:Connect(function(info)
	local mine = info.Paid and info.Paid[tostring(player.UserId)]
	local text = `{info.Result}! {info.PackageName}`
	if info.Reason then
		text ..= ` ({info.Reason})`
	end
	if mine then
		text ..= `  +${mine.Cash}  +{mine.Stars} stars`
	end
	if info.Bullseye then
		text ..= "  BULLSEYE"
	end
	showToast(text, if info.Result == "Perfect" or info.Result == "Good" then "good" else "bad")
end)

Remotes.Get("Notify").OnClientEvent:Connect(showToast)

RunService.RenderStepped:Connect(function()
	local operating = player:GetAttribute("OperatingLauncher")
	if operating and operating ~= "" then
		local readyIn = (player:GetAttribute("LauncherReadyAt") or 0) - workspace:GetServerTimeNow()
		launcherLabel.Visible = true
		launcherLabel.Text = `Mode: {player:GetAttribute("LaunchMode")} (F)   Exit (X)\nHold click/Space to charge` .. (if readyIn > 0 then string.format("   Reload %.1fs", readyIn) else "")
	else
		launcherLabel.Visible = false
	end
	if player:GetAttribute("Charging") then
		meterBack.Visible = true
		local power = LaunchMath.PowerAt(workspace:GetServerTimeNow() - (player:GetAttribute("ChargeStart") or 0))
		meterFill.Size = UDim2.fromScale(power, 1)
	else
		meterBack.Visible = false
	end
end)
