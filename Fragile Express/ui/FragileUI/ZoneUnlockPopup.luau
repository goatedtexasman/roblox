--!nonstrict
-- ZoneUnlockPopup: celebration when the crew opens a new zone (ZoneUnlocked from ZoneService).
-- ScreenGui name: "ZoneUnlock".

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)

local ZoneUnlockPopup = {}
ZoneUnlockPopup.__index = ZoneUnlockPopup

function ZoneUnlockPopup.new()
	local self = setmetatable({}, ZoneUnlockPopup)
	local gui = Util.screenGui("ZoneUnlock", 8)
	self.gui = gui
	local card = Util.create("Frame", {
		Name = "Card",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.4),
		Size = UDim2.fromOffset(460, 170),
		BackgroundColor3 = Theme.Colors.Panel,
		Visible = false,
		Parent = gui,
	}, { Util.corner(UDim.new(0, 18)), Util.stroke(4, Theme.Colors.Gold), Util.padding(12), Util.list(Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Center) })
	Util.autoScale(card)
	self.card = card
	self.scale = Util.create("UIScale", { Parent = card })
	Util.label({ Text = "🔓 NEW ZONE UNLOCKED!", TextSize = 22, TextColor3 = Theme.Colors.Gold, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 26), LayoutOrder = 1, Parent = card })
	self.nameLabel = Util.label({ Text = "", TextSize = 40, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 46), LayoutOrder = 2, StrokeThickness = 3, Parent = card })
	self.subLabel = Util.label({ Text = "", TextSize = 18, Font = Theme.FontBody, TextColor3 = Theme.Colors.Cash, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, 0, 0, 22), LayoutOrder = 3, Parent = card })
	Util.button({ Text = "LET'S GO!", Size = UDim2.fromOffset(160, 38), BackgroundColor3 = Theme.Colors.Success, LayoutOrder = 4, Parent = card }, function()
		self.card.Visible = false
	end)

	Remotes.on(Remotes.Names.ZoneUnlocked, function(info)
		self:show(info or {})
	end)
	return self
end

function ZoneUnlockPopup:show(info)
	self.nameLabel.Text = string.upper(tostring(info.Name or "New zone"))
	self.subLabel.Text = ("Pays x%s  ·  the gate is open!"):format(tostring(info.PayMultiplier or "?"))
	self.card.Visible = true
	self.scale.Scale = 0.3
	Util.tween(self.scale, 0.45, { Scale = 1 }, Enum.EasingStyle.Back)
	local token = {}
	self.token = token
	task.delay(7, function()
		if self.token == token then
			self.card.Visible = false
		end
	end)
end

return ZoneUnlockPopup
