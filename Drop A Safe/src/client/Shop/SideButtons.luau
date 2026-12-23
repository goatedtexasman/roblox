--[[
	The UPGRADES and SHOP buttons on the left of the screen.
	  local buttons = SideButtons.New(screen, onUpgrades, onShop)
	  buttons.Badge   the green dot on UPGRADES
	Computers: one above the other, under the chat. Phones and tablets: side by side under the
	cash plate, which keeps them above the thumbstick. HudController places the plate and the
	toasts, so change both together.
]]
local Theme = require(script.Parent.Parent.UI.Theme)
local Hexagon = require(script.Parent.Parent.UI.Hexagon)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)

local SideButtons = {}

function SideButtons.New(screen, onUpgrades, onShop)
	local upgrades = Theme.Button({ Name = "UpgradesButton", Parent = screen, Text = "", BackgroundColor3 = Theme.Gold })
	local upgradesWord = Theme.Text({ Name = "Word", Parent = upgrades, Text = "UPGRADES", FontFace = Theme.Font, TextColor3 = Theme.Ink, TextXAlignment = Enum.TextXAlignment.Center })
	Theme.Stroke(3, Theme.Ink, true).Parent = upgrades
	-- A little front of a store, like the top of the shop board
	local shop = Theme.Button({ Name = "ShopButton", Parent = screen, Text = "", BackgroundColor3 = Theme.Board })
	Theme.Stroke(3, Theme.Ink, true).Parent = shop
	local word = Theme.Text({ Name = "Word", Parent = shop, Text = "SHOP", FontFace = Theme.Font, TextColor3 = Theme.Gold, TextXAlignment = Enum.TextXAlignment.Center })
	Sign.Awning({ Name = "Awning", Parent = shop, Size = UDim2.fromScale(1, 0.36) }, 7)

	-- Three hexagons of the upgrade tree
	local comb = Theme.New("Frame", { Name = "Comb", Parent = upgrades, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 8, 0.5, -2), Size = UDim2.fromOffset(32, 34) })
	for _, at in { { 0, 0 }, { 0, 1 }, { 1, 0 } } do
		local place = Hexagon.Place(at, 9)
		Hexagon.New({ Parent = comb, Position = UDim2.fromOffset(9 + place.X, 9 + place.Y) }, 8, Theme.Ink)
	end

	local badge = Theme.New("Frame", {
		Name = "Badge", Parent = upgrades, Visible = false, BackgroundColor3 = Theme.Green, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(2, 2), Size = UDim2.fromOffset(18, 18), ZIndex = 3,
	}, { Theme.Corner(9), Theme.Stroke(2.5, Theme.Ink, true) })
	local upgradesKey = Theme.KeyCap({ Parent = upgrades, Rotation = 6, ZIndex = 3 })
	local shopKey = Theme.KeyCap({ Parent = shop, Rotation = 6, ZIndex = 3 })

	Layout.Bind(function()
		local small = Layout.Small
		local beside = small or Layout.Touch
		for cap, name in { [upgradesKey] = Layout.Key("G", "Y") or "", [shopKey] = Layout.Key("B", "LEFT") or "" } do
			cap.Visible, cap.Text = name ~= "", name
			local width = if #name > 1 then 44 else 26
			if small then
				cap.AnchorPoint, cap.Position, cap.Size, cap.TextSize = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 1, -6), UDim2.fromOffset(width - 8, 16), 12
			else
				cap.AnchorPoint, cap.Position, cap.Size, cap.TextSize = Vector2.new(1, 0.5), UDim2.new(1, 12, 0.5, 2), UDim2.fromOffset(width, 26), 18
			end
		end
		if small then
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.fromOffset(12, 58), UDim2.fromOffset(84, 40), 19
			shop.Position, shop.Size, word.TextSize = UDim2.fromOffset(104, 58), UDim2.fromOffset(66, 40), 21
		elseif beside then
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.new(0, 18, 0.36, 92), UDim2.fromOffset(132, 52), 28
			shop.Position, shop.Size, word.TextSize = UDim2.new(0, 160, 0.36, 92), UDim2.fromOffset(108, 52), 30
		else
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.new(0, 18, 0.5, -26), UDim2.fromOffset(170, 52), 29
			shop.Position, shop.Size, word.TextSize = UDim2.new(0, 18, 0.5, 40), UDim2.fromOffset(170, 58), 34
		end
		-- The hexagons only fit on a computer
		comb.Visible = not beside
		local left = if comb.Visible then 38 else 0
		upgradesWord.Position, upgradesWord.Size = UDim2.fromOffset(left, 0), UDim2.new(1, -left - (if comb.Visible then 16 else 0), 1, -3)
		word.Position, word.Size = UDim2.fromScale(0, 0.32), UDim2.fromScale(1, 0.62)
	end)

	upgrades.Activated:Connect(onUpgrades)
	shop.Activated:Connect(onShop)
	return { Badge = badge }
end

return SideButtons
