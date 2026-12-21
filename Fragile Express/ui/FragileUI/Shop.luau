--!nonstrict
-- Shop screen: Robux products (placeholder until real IDs exist). ScreenGui "Shop".
-- Products and prices come from the design doc (ShopService). Prices are the doc's guesses
-- and are only shown until a real ID is set; with a real ID the live Robux price is used.
--
-- HOW TO GO LIVE: create the game pass / developer product on the Creator Dashboard and paste
-- its ID into `id` below. id = 0 shows the card with a "Soon" button.
-- 2x Cash reads its ID from the shared Config.Economy.DoubleCashGamePassId (set it there once,
-- the server's EconomyService uses the same value) and ownership from the HasDoubleCash attribute.
-- The server (ShopService) must still grant the benefit and handle ProcessReceipt for dev products.
--
-- Skin ownership for dev-product skins (GUESS): the server sets a comma-separated player
-- attribute OwnedSkins ("PirateCannon,RocketSlingshot") and EquippedSkin ("PirateCannon").
-- Equip fires EquipSkin(skinId) (GUESS). Skins and VIP Depot are not in the MVP, so their ids stay 0.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local GameConfig = require(script.Parent.GameConfig)

local Shop = {}
Shop.__index = Shop

local player = Players.LocalPlayer

Shop.Passes = {
	{ key = "DoubleCash", title = "2x Cash", icon = "💰", desc = "Doubles Cash from every delivery.", id = 0, price = 249, color = Theme.Colors.Cash, mvp = true },
	{ key = "VIPDepot", title = "VIP Depot", icon = "👑", desc = "Private VIP launch pad, +1 order slot, gold uniform, VIP chat tag.", id = 0, price = 349, color = Theme.Colors.Gold },
}

-- Launcher skins are developer products in the doc (49 to 149 R$ each). Individual prices are guesses.
Shop.Skins = {
	{ key = "PirateCannon", title = "Pirate Cannon", icon = "⚓", id = 0, price = 149, color = Color3.fromRGB(120, 80, 50) },
	{ key = "RocketSlingshot", title = "Rocket Slingshot", icon = "🚀", id = 0, price = 99, color = Color3.fromRGB(90, 120, 255) },
	{ key = "CandyCaneSlingshot", title = "Candy Cane Slingshot", icon = "🍬", id = 0, price = 49, color = Color3.fromRGB(235, 70, 90) },
}

local function ownedSkins(): { [string]: boolean }
	local set = {}
	local raw = player:GetAttribute("OwnedSkins")
	if typeof(raw) == "string" then
		for key in raw:gmatch("[^,%s]+") do
			set[key] = true
		end
	end
	return set
end

function Shop.new(toast: ((string, string?) -> ())?)
	local self = setmetatable({}, Shop)
	local gui = Util.screenGui("Shop", 5)
	self.gui = gui
	self.toast = toast or function(text)
		print("[FragileUI]", text)
	end
	self.ownedPasses = {}
	self.cards = {}
	if Shop.Passes[1].id == 0 and GameConfig.Economy then
		Shop.Passes[1].id = GameConfig.Economy.DoubleCashGamePassId or 0
	end

	self.modal = Util.modal(gui, {
		title = "SHOP",
		size = Vector2.new(600, 360),
		accent = Theme.Colors.Primary,
		onOpen = function()
			self:refresh()
		end,
	})

	local list = Util.create("ScrollingFrame", {
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		Parent = self.modal.content,
	}, { Util.list(Enum.FillDirection.Vertical, 8) })

	local function section(text, order)
		Util.label({ Text = text, TextSize = 20, TextColor3 = Theme.Colors.Primary, Size = UDim2.new(1, 0, 0, 24), LayoutOrder = order, Parent = list })
		local grid = Util.create("Frame", {
			BackgroundTransparency = 1,
			Size = UDim2.new(1, -10, 0, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			LayoutOrder = order + 1,
			Parent = list,
		}, {
			Util.create("UIGridLayout", {
				CellSize = UDim2.fromOffset(174, 170),
				CellPadding = UDim2.fromOffset(8, 8),
				SortOrder = Enum.SortOrder.LayoutOrder,
			}),
		})
		return grid
	end

	local perks = section("Game passes", 1)
	for i, p in Shop.Passes do
		self.cards[p.key] = self:_card(perks, p, i, "pass")
	end
	local skins = section("Launcher skins", 3)
	for i, s in Shop.Skins do
		self.cards[s.key] = self:_card(skins, s, i, "skin")
	end

	-- Real price + ownership lookups for anything with an ID
	task.spawn(function()
		for _, p in Shop.Passes do
			if p.id ~= 0 then
				local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, p.id, Enum.InfoType.GamePass)
				if ok and info and info.PriceInRobux then
					p.price = info.PriceInRobux
				end
				local okOwn, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, p.id)
				self.ownedPasses[p.key] = okOwn and owns or false
			end
		end
		for _, s in Shop.Skins do
			if s.id ~= 0 then
				local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, s.id, Enum.InfoType.Product)
				if ok and info and info.PriceInRobux then
					s.price = info.PriceInRobux
				end
			end
		end
		self:refresh()
	end)

	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(who, passId, purchased)
		if who ~= player or not purchased then
			return
		end
		for _, p in Shop.Passes do
			if p.id == passId then
				self.ownedPasses[p.key] = true
				self.toast(p.title .. " unlocked! Thanks for the support!", "success")
			end
		end
		self:refresh()
	end)
	player:GetAttributeChangedSignal("HasDoubleCash"):Connect(function()
		self:refresh()
	end)
	player:GetAttributeChangedSignal("OwnedSkins"):Connect(function()
		self:refresh()
	end)
	player:GetAttributeChangedSignal("EquippedSkin"):Connect(function()
		self:refresh()
	end)

	return self
end

function Shop:_card(parent: Instance, item, order: number, kind: string)
	local card = Util.create("Frame", {
		Name = item.key,
		BackgroundColor3 = Theme.Colors.PanelLight,
		LayoutOrder = order,
		Parent = parent,
	}, { Util.corner(), Util.stroke(3) })
	Util.create("Frame", {
		BackgroundColor3 = item.color,
		Position = UDim2.fromOffset(8, 8),
		Size = UDim2.new(1, -16, 0, 56),
		Parent = card,
	}, {
		Util.corner(UDim.new(0, 10)),
		Util.stroke(2),
		Util.label({ Text = item.icon, TextSize = 36, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.fromScale(1, 1) }),
	})
	Util.label({ Text = item.title, TextSize = 18, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true, Position = UDim2.fromOffset(6, 66), Size = UDim2.new(1, -12, 0, 22), Parent = card })
	Util.label({
		Text = item.desc or "Cosmetic launcher skin.",
		TextSize = 11,
		Font = Theme.FontBody,
		TextColor3 = Theme.Colors.TextDim,
		TextXAlignment = Enum.TextXAlignment.Center,
		TextYAlignment = Enum.TextYAlignment.Top,
		TextWrapped = true,
		Position = UDim2.fromOffset(6, 88),
		Size = UDim2.new(1, -12, 0, 32),
		Parent = card,
	})
	local btn = Util.button({
		Name = "Buy",
		Text = "R$ " .. item.price,
		TextSize = 18,
		BackgroundColor3 = Theme.Colors.Success,
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -8),
		Size = UDim2.new(1, -16, 0, 40),
		Parent = card,
	}, function()
		self:_press(item, kind)
	end)
	return { frame = card, button = btn, item = item, kind = kind }
end

function Shop:_press(item, kind: string)
	if kind == "skin" and ownedSkins()[item.key] then
		Remotes.fire(Remotes.Names.EquipSkin, item.key)
		return
	end
	if kind == "pass" and self.ownedPasses[item.key] then
		return
	end
	if item.id == 0 then
		self.toast(item.title .. " is coming soon!", "info")
		return
	end
	if kind == "pass" then
		MarketplaceService:PromptGamePassPurchase(player, item.id)
	else
		MarketplaceService:PromptProductPurchase(player, item.id)
	end
end

function Shop:refresh()
	local skins = ownedSkins()
	local equipped = player:GetAttribute("EquippedSkin")
	if player:GetAttribute("HasDoubleCash") == true then
		self.ownedPasses.DoubleCash = true
	end
	for _, card in self.cards do
		local item, btn = card.item, card.button
		if card.kind == "pass" and self.ownedPasses[item.key] then
			btn.Text = "OWNED"
			Util.setButtonEnabled(btn, false, Theme.Colors.Gold)
		elseif card.kind == "skin" and skins[item.key] then
			local isOn = equipped == item.key
			btn.Text = if isOn then "EQUIPPED" else "EQUIP"
			Util.setButtonColor(btn, Theme.Colors.Secondary)
			Util.setButtonEnabled(btn, not isOn, Theme.Colors.Gold)
		elseif item.id == 0 then
			btn.Text = "SOON"
			Util.setButtonColor(btn, Theme.Colors.Disabled)
			Util.setButtonEnabled(btn, true)
		else
			btn.Text = "R$ " .. tostring(item.price)
			Util.setButtonColor(btn, Theme.Colors.Success)
			Util.setButtonEnabled(btn, true)
		end
	end
end

return Shop
