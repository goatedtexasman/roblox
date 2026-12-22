-- The Upgrades panel.
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)

local ShopController = {}
local player = Players.LocalPlayer

function ShopController.Start()
	local screen = Theme.Screen("Shop", 5)
	local open = Theme.Button({
		Name = "Open", Parent = screen, Text = "Upgrades (G)", BackgroundColor3 = Theme.Blue,
		AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 16, 0.5, 0), Size = UDim2.fromOffset(150, 54),
	})
	local panel = Theme.New("Frame", {
		Name = "Panel", Parent = screen, Visible = false, BackgroundColor3 = Theme.Panel, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(0.92, 0, 0.8, 0),
	}, {
		Theme.Corner(20), Theme.Stroke(4, Theme.Dark, true),
		Theme.New("UISizeConstraint", { MaxSize = Vector2.new(560, 430) }),
	})
	Theme.Label({ Parent = panel, Text = "UPGRADES", Position = UDim2.fromScale(0.05, 0.03), Size = UDim2.fromScale(0.7, 0.12), TextXAlignment = Enum.TextXAlignment.Left })
	local close = Theme.Button({ Parent = panel, Text = "X", BackgroundColor3 = Theme.Red, AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(0.97, 0.03), Size = UDim2.fromScale(0.09, 0.11) })

	local rows = {}
	local function row(index, title, blurb)
		local frame = Theme.New("Frame", {
			Parent = panel, BackgroundColor3 = Theme.Dark, Position = UDim2.fromScale(0.03, 0.18 + (index - 1) * 0.2), Size = UDim2.fromScale(0.94, 0.18),
		}, { Theme.Corner(12) })
		local name = Theme.Label({ Parent = frame, Text = title, Position = UDim2.fromScale(0.03, 0.08), Size = UDim2.fromScale(0.6, 0.48), TextXAlignment = Enum.TextXAlignment.Left })
		Theme.Label({ Parent = frame, Text = blurb, TextColor3 = Color3.fromRGB(190, 195, 215), Position = UDim2.fromScale(0.03, 0.58), Size = UDim2.fromScale(0.62, 0.32), TextXAlignment = Enum.TextXAlignment.Left })
		local buy = Theme.Button({ Parent = frame, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(0.98, 0.5), Size = UDim2.fromScale(0.3, 0.76) })
		return { Name = name, Buy = buy }
	end
	for i, id in Upgrades.Order do
		rows[id] = row(i, Upgrades[id].Name, Upgrades[id].Blurb)
		rows[id].Buy.Activated:Connect(function()
			Remotes.BuyUpgrade:FireServer(id)
		end)
	end
	-- Rebirth wipes progress, so it takes two presses
	local rebirth = row(#Upgrades.Order + 1, "Rebirth", "Start over with +50% income, forever.")
	local confirmUntil = 0

	local function refresh()
		local cash = player:GetAttribute("Cash") or 0
		for _, id in Upgrades.Order do
			local upgrade = Upgrades[id]
			local level = player:GetAttribute(id) or upgrade.Start
			local maxed = level >= upgrade.Max
			rows[id].Name.Text = string.format("%s  %d/%d", upgrade.Name, level, upgrade.Max)
			rows[id].Buy.Text = if maxed then "MAX" else Format.Cash(upgrade.Cost(level))
			rows[id].Buy.BackgroundColor3 = if maxed or cash < upgrade.Cost(level) then Theme.Grey else Theme.Green
		end
		local cost = Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0)
		rebirth.Buy.Text = if os.clock() < confirmUntil then "Lose all? Yes!" else Format.Cash(cost)
		rebirth.Buy.BackgroundColor3 = if cash < cost then Theme.Grey else Theme.Gold
	end
	rebirth.Buy.Activated:Connect(function()
		if (player:GetAttribute("Cash") or 0) < Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0) then
			return
		end
		if os.clock() < confirmUntil then
			confirmUntil = 0
			Remotes.Rebirth:FireServer()
		else
			confirmUntil = os.clock() + 4
			task.delay(4.1, refresh)
		end
		refresh()
	end)
	for _, key in { "Cash", "Rebirths", "Lift", "Strength", "Slots" } do
		player:GetAttributeChangedSignal(key):Connect(refresh)
	end
	refresh()

	local function toggle()
		panel.Visible = not panel.Visible
	end
	open.Activated:Connect(toggle)
	close.Activated:Connect(toggle)
	UserInputService.InputBegan:Connect(function(input, handled)
		if not handled and (input.KeyCode == Enum.KeyCode.G or input.KeyCode == Enum.KeyCode.ButtonY) then
			toggle()
		end
	end)
end

return ShopController
