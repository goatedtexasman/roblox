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
	local upgradesWord = Theme.Text({ Name = "Word", Parent = upgrades, ZIndex = 2, Text = "UPGRADES", FontFace = Theme.Font, TextColor3 = Theme.Ink, TextXAlignment = Enum.TextXAlignment.Center })
	Theme.Stroke(3, Theme.Ink, true).Parent = upgrades
	-- A little front of a store, like the top of the shop board
	local shop = Theme.Button({ Name = "ShopButton", Parent = screen, Text = "", BackgroundColor3 = Theme.Board })
	Theme.Stroke(3, Theme.Ink, true).Parent = shop
	local word = Theme.Text({ Name = "Word", Parent = shop, Text = "SHOP", FontFace = Theme.Font, TextColor3 = Theme.Gold, TextXAlignment = Enum.TextXAlignment.Center })
	-- The roof sticks out past the walls and throws a shadow on them
	Theme.New("Frame", { Name = "Shade", Parent = shop, BackgroundColor3 = Theme.Ink, BackgroundTransparency = 0.45, BorderSizePixel = 0, Size = UDim2.new(1, 0, 0.36, 3) })
	Sign.Awning({ Name = "Awning", Parent = shop, Position = UDim2.fromOffset(-4, -2), Size = UDim2.new(1, 8, 0.36, 2) }, 7)

	-- Three hexagons of the upgrade tree: beside the word on a computer, faint behind it elsewhere
	local comb = Theme.New("Frame", { Name = "Comb", Parent = upgrades, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1) })
	local hexes = {}
	for _, at in { { 0, 0 }, { 0, 1 }, { 1, 0 } } do
		hexes[Hexagon.New({ Parent = comb }, 8, Theme.Ink)] = at
	end
	local function placeComb(corner, side, color)
		for hexagon, at in hexes do
			local place = Hexagon.Place(at, side + 1)
			Hexagon.Paint(hexagon, side, color)
			hexagon.Position = corner + UDim2.fromOffset(place.X, place.Y)
		end
	end

	-- Shows up when an upgrade is affordable. The arrow is two turned bars.
	local badge = Theme.New("Frame", {
		Name = "Badge", Parent = upgrades, Visible = false, BackgroundColor3 = Theme.Green, AnchorPoint = Vector2.new(0.5, 0.5), ZIndex = 3,
	}, { Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }), Theme.Stroke(2.5, Theme.Ink, true) })
	for _, turn in { -1, 1 } do
		Theme.New("Frame", {
			Name = "Arrow", Parent = badge, BorderSizePixel = 0, BackgroundColor3 = Theme.Ink, AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5 + turn * 0.14, 0.48), Size = UDim2.fromScale(0.46, 0.18), Rotation = turn * 45,
		})
	end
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
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.fromOffset(12, 58), UDim2.fromOffset(90, 40), 19
			shop.Position, shop.Size, word.TextSize = UDim2.fromOffset(112, 58), UDim2.fromOffset(56, 40), 20
		elseif beside then
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.new(0, 18, 0.36, 92), UDim2.fromOffset(138, 52), 28
			shop.Position, shop.Size, word.TextSize = UDim2.new(0, 168, 0.36, 92), UDim2.fromOffset(98, 52), 30
		else
			upgrades.Position, upgrades.Size, upgradesWord.TextSize = UDim2.new(0, 18, 0.5, -26), UDim2.fromOffset(170, 52), 29
			shop.Position, shop.Size, word.TextSize = UDim2.new(0, 18, 0.5, 40), UDim2.fromOffset(170, 58), 34
		end
		local left, right = 0, 0
		if beside then
			local side = if small then 7 else 9
			placeComb(UDim2.new(1, -side * 3.2, 0.5, -side - 2), side, Theme.Gold:Lerp(Theme.Ink, 0.22))
		else
			left, right = 38, 16
			placeComb(UDim2.new(0, 17, 0.5, -10), 8, Theme.Ink)
		end
		upgradesWord.Position, upgradesWord.Size = UDim2.fromOffset(left, 0), UDim2.new(1, -left - right, 1, -3)
		badge.Position, badge.Size = UDim2.new(1, if small then -8 else -4, 0, if small then 4 else 2), if small then UDim2.fromOffset(15, 15) else UDim2.fromOffset(20, 20)
		word.Position, word.Size = UDim2.fromScale(0, 0.32), UDim2.fromScale(1, 0.62)
	end)

	upgrades.Activated:Connect(onUpgrades)
	shop.Activated:Connect(onShop)
	return { Badge = badge }
end

return SideButtons
