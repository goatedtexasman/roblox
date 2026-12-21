--!nonstrict
-- UpgradeShop screen: spend the crew company wallet on crew-wide upgrades and launchers.
-- ScreenGui name: "UpgradeShop" (from the design doc).
--
-- Prices, caps and launcher tiers come from the shared Config (GameConfig), so they always
-- match UpgradeService. Levels and ownership come from player attributes Upgrade_<id> and
-- OwnsLauncher_<tier>. Buying fires BuyUpgrade(id). Only the crew host may spend the wallet
-- (server rule), so guests see the prices but the buttons are locked.

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local Company = require(script.Parent.Company)
local GameConfig = require(script.Parent.GameConfig)

local UpgradeShop = {}
UpgradeShop.__index = UpgradeShop

-- Display info for each track (effects text from the design doc)
UpgradeShop.Tracks = {
	{ id = "Power", icon = "💥", effect = "+8% launch range per level", color = Theme.Colors.Danger },
	{ id = "AimAssist", icon = "🎯", effect = "+10% of the arc shown in the preview", color = Theme.Colors.Secondary },
	{ id = "BubbleWrap", icon = "📦", effect = "+6 Integrity on every package", color = Theme.Colors.Purple },
	{ id = "Reload", icon = "⏱", effect = "-8% launcher cooldown", color = Theme.Colors.Success },
}
UpgradeShop.Launchers = {
	{ id = "Cannon", icon = "💣", color = Color3.fromRGB(90, 95, 120) },
	{ id = "MegaCannon", icon = "🚀", color = Color3.fromRGB(200, 90, 40) },
}

function UpgradeShop.new()
	local self = setmetatable({}, UpgradeShop)
	local gui = Util.screenGui("UpgradeShop", 5)
	self.gui = gui
	self.rows = {}
	self.pending = {}

	self.modal = Util.modal(gui, {
		title = "UPGRADES",
		size = Vector2.new(560, 370),
		accent = Theme.Colors.Secondary,
		onOpen = function()
			self:refresh()
		end,
	})
	local c = self.modal.content

	self.walletLabel = Util.label({ Text = "Company wallet: $0", TextSize = 18, TextColor3 = Theme.Colors.Cash, Size = UDim2.new(1, 0, 0, 22), Parent = c })
	self.noteLabel = Util.label({
		Text = "Upgrades are shared by your whole crew company.",
		TextSize = 12,
		Font = Theme.FontBody,
		TextColor3 = Theme.Colors.TextDim,
		Position = UDim2.fromOffset(0, 22),
		Size = UDim2.new(1, 0, 0, 16),
		Parent = c,
	})

	local list = Util.create("ScrollingFrame", {
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.fromOffset(0, 44),
		Size = UDim2.new(1, 0, 1, -44),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		Parent = c,
	}, { Util.list(Enum.FillDirection.Vertical, 8) })
	self.list = list

	for i, track in UpgradeShop.Tracks do
		local def = GameConfig.Upgrades[track.id]
		if def then
			self.rows[track.id] = self:_row(track.id, def.DisplayName, track.icon, track.effect, track.color, i, GameConfig.UpgradeMaxLevel(track.id))
		end
	end
	for i, l in UpgradeShop.Launchers do
		local def = GameConfig.LauncherTiers[l.id]
		if def then
			local zone = GameConfig.Zones[def.RequiresZone]
			local effect = ("Range %d studs. Needs %s"):format(def.Range, if zone then zone.Name else "Zone " .. def.RequiresZone)
			self.rows[l.id] = self:_row(l.id, def.DisplayName, l.icon, effect, l.color, 100 + i, nil)
		end
	end

	Company.onCashChanged(function()
		self:refresh()
	end)
	Company.onCompanyChanged(function()
		table.clear(self.pending)
		self:refresh()
	end)
	return self
end

function UpgradeShop:_row(id: string, title: string, icon: string, effect: string, color: Color3, order: number, maxLevel: number?)
	local row = Util.create("Frame", {
		Name = id,
		BackgroundColor3 = Theme.Colors.PanelLight,
		Size = UDim2.new(1, -10, 0, 76),
		LayoutOrder = order,
		Parent = self.list,
	}, { Util.corner(), Util.stroke(3) })

	Util.create("Frame", {
		BackgroundColor3 = color,
		Position = UDim2.fromOffset(10, 10),
		Size = UDim2.fromOffset(56, 56),
		Parent = row,
	}, {
		Util.corner(UDim.new(0, 12)),
		Util.stroke(3),
		Util.label({ Text = icon, TextSize = 30, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.fromScale(1, 1) }),
	})

	local nameLabel = Util.label({ Text = title, TextSize = 22, Position = UDim2.fromOffset(76, 6), Size = UDim2.new(1, -230, 0, 26), Parent = row })
	Util.label({ Text = effect, TextSize = 13, Font = Theme.FontBody, TextColor3 = Theme.Colors.TextDim, TextWrapped = true, Position = UDim2.fromOffset(76, 32), Size = UDim2.new(1, -230, 0, 18), Parent = row })

	local pipList = {}
	if maxLevel then
		local pips = Util.create("Frame", {
			BackgroundTransparency = 1,
			Position = UDim2.fromOffset(76, 54),
			Size = UDim2.new(1, -230, 0, 12),
			Parent = row,
		}, { Util.list(Enum.FillDirection.Horizontal, 3) })
		for i = 1, maxLevel do
			pipList[i] = Util.create("Frame", { BackgroundColor3 = Theme.Colors.StarEmpty, Size = UDim2.fromOffset(16, 10), LayoutOrder = i, Parent = pips }, { Util.corner(UDim.new(0, 3)) })
		end
	end

	local buy = Util.button({
		Name = "Buy",
		Text = "$0",
		TextSize = 20,
		TextWrapped = true,
		BackgroundColor3 = Theme.Colors.Success,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -10, 0.5, 0),
		Size = UDim2.fromOffset(140, 52),
		Parent = row,
	}, function()
		self:_buy(id)
	end)

	return { title = title, color = color, isLauncher = maxLevel == nil, nameLabel = nameLabel, pips = pipList, buy = buy }
end

-- Returns cost (or nil when maxed / owned) and a short reason it can't be bought.
function UpgradeShop:_status(id: string, row): (number?, string?)
	if row.isLauncher then
		local def = GameConfig.LauncherTiers[id]
		if Company.ownsLauncher(id) then
			return nil, "OWNED"
		end
		if Company.zoneUnlocked() < def.RequiresZone then
			return def.Cost, "LOCKED"
		end
		return def.Cost, nil
	end
	local level = Company.getUpgradeLevel(id)
	local cost = GameConfig.UpgradeCost(id, level)
	if not cost then
		return nil, "MAX"
	end
	return cost, nil
end

function UpgradeShop:_buy(id: string)
	local row = self.rows[id]
	if not row or self.pending[id] or not Company.isHost() then
		return
	end
	local cost, blocked = self:_status(id, row)
	if blocked or not cost or Company.getCash() < cost then
		return
	end
	self.pending[id] = true
	Remotes.fire(Remotes.Names.BuyUpgrade, id)
	self:refresh()
	task.delay(3, function() -- unlock again if the server never answers
		if self.pending[id] then
			self.pending[id] = nil
			self:refresh()
		end
	end)
end

function UpgradeShop:refresh()
	local cash = Company.getCash()
	local host = Company.isHost()
	self.walletLabel.Text = ("%s wallet: %s"):format(Company.getName(), Util.formatCash(cash))
	self.noteLabel.Text = if host then "Upgrades are shared by your whole crew company." else "Only your crew host can spend the company wallet."
	for id, row in self.rows do
		local cost, blocked = self:_status(id, row)
		if not row.isLauncher then
			local level = Company.getUpgradeLevel(id)
			local maxL = GameConfig.UpgradeMaxLevel(id)
			row.nameLabel.Text = ("%s  Lv %d/%d"):format(row.title, level, maxL)
			for i, pip in row.pips do
				pip.BackgroundColor3 = if i <= level then row.color else Theme.Colors.StarEmpty
			end
		end
		if blocked == "MAX" or blocked == "OWNED" then
			row.buy.Text = blocked
			Util.setButtonEnabled(row.buy, false, Theme.Colors.Gold)
		elseif blocked == "LOCKED" then
			row.buy.Text = "🔒 " .. Util.formatCash(cost or 0)
			Util.setButtonEnabled(row.buy, false)
		elseif self.pending[id] then
			row.buy.Text = "..."
			Util.setButtonEnabled(row.buy, false)
		else
			row.buy.Text = Util.formatCash(cost or 0)
			Util.setButtonEnabled(row.buy, host and cash >= (cost or math.huge))
		end
	end
end

return UpgradeShop
