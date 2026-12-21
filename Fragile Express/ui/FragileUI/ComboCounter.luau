--!nonstrict
-- ComboCounter screen (design doc UI list): catch-and-relay combo counter for the whole crew.
-- ScreenGui name: "ComboCounter". Data: ComboUpdated from ComboTracker.
--   Catch   "CAUGHT!" plus a bar for the relay window (RelayDeadline)
--   Relay   "RELAY xN  +N*25%" pop
--   SetDown "SET DOWN GENTLY"
--   End     keeps the count if the delivery landed; a 4-link Perfect gets a big celebration
-- Server-wide Announcement banners (Legendary Perfect, 4-link relay) show here too.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local GameConfig = require(script.Parent.GameConfig)

local ComboCounter = {}
ComboCounter.__index = ComboCounter

local player = Players.LocalPlayer

local function perLink(): number
	return (GameConfig.Catch and GameConfig.Catch.ComboPerLink) or 0.25
end

local function maxLinks(): number
	return (GameConfig.Catch and GameConfig.Catch.ComboMaxLinks) or 4
end

function ComboCounter.new()
	local self = setmetatable({}, ComboCounter)
	local gui = Util.screenGui("ComboCounter", 6)
	self.gui = gui

	local holder = Util.create("Frame", {
		Name = "Combo",
		BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -16, 0.38, 0),
		Size = UDim2.fromOffset(240, 120),
		Visible = false,
		Parent = gui,
	})
	Util.autoScale(holder)
	self.holder = holder
	self.title = Util.label({ Text = "", TextSize = 40, TextXAlignment = Enum.TextXAlignment.Right, Size = UDim2.new(1, 0, 0, 44), StrokeThickness = 4, Parent = holder })
	self.sub = Util.label({ Text = "", TextSize = 20, TextXAlignment = Enum.TextXAlignment.Right, Position = UDim2.fromOffset(0, 46), Size = UDim2.new(1, 0, 0, 24), TextColor3 = Theme.Colors.Cash, Parent = holder })
	local bar = Util.create("Frame", {
		BackgroundColor3 = Theme.Colors.PanelDark,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, 0, 0, 76),
		Size = UDim2.fromOffset(180, 14),
		Visible = false,
		Parent = holder,
	}, { Util.corner(UDim.new(1, 0)), Util.stroke(2) })
	self.bar = bar
	self.barFill = Util.create("Frame", { BackgroundColor3 = Theme.Colors.Secondary, Size = UDim2.fromScale(1, 1), Parent = bar }, { Util.corner(UDim.new(1, 0)) })
	self.scale = Util.create("UIScale", { Parent = self.title })

	-- Announcement banner (top, server-wide)
	self.banner = Util.create("Frame", {
		Name = "Banner",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, -80),
		Size = UDim2.fromOffset(560, 54),
		BackgroundColor3 = Theme.Colors.Gold,
		Visible = false,
		Parent = gui,
	}, { Util.corner(UDim.new(0, 14)), Util.stroke(4) })
	Util.autoScale(self.banner)
	self.bannerText = Util.label({ Text = "", TextSize = 22, TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.new(1, -20, 1, 0), Position = UDim2.fromOffset(10, 0), Parent = self.banner })

	self.deadline = nil
	self.token = 0
	RunService.RenderStepped:Connect(function()
		if self.deadline then
			local window = (GameConfig.Catch and GameConfig.Catch.RelayWindow) or 3
			local left = self.deadline - workspace:GetServerTimeNow()
			if left <= 0 then
				self.deadline = nil
				self.bar.Visible = false
			else
				self.barFill.Size = UDim2.fromScale(math.clamp(left / window, 0, 1), 1)
			end
		end
	end)

	Remotes.on(Remotes.Names.ComboUpdated, function(info)
		self:onCombo(info or {})
	end)
	Remotes.on(Remotes.Names.Announcement, function(text, kind)
		self:announce(tostring(text), kind)
	end)
	return self
end

function ComboCounter:_show(title: string, sub: string, color: Color3, hold: number)
	self.token += 1
	local token = self.token
	self.holder.Visible = true
	self.title.Text = title
	self.title.TextColor3 = color
	self.sub.Text = sub
	self.scale.Scale = 1.6
	Util.tween(self.scale, 0.35, { Scale = 1 }, Enum.EasingStyle.Back)
	task.delay(hold, function()
		if self.token == token then
			self.holder.Visible = false
			self.deadline = nil
			self.bar.Visible = false
		end
	end)
end

function ComboCounter:onCombo(info)
	local links = info.Links or 0
	local mine = info.UserId == player.UserId
	if info.Event == "Catch" then
		local who = if mine then "CAUGHT!" else "TEAMMATE CAUGHT IT!"
		self:_show(who, if links > 0 then ("Relay x%d so far"):format(links) else "Relay it or set it down", Theme.Colors.Secondary, 6)
		self.deadline = info.RelayDeadline
		self.bar.Visible = mine and info.RelayDeadline ~= nil
	elseif info.Event == "Relay" then
		self.deadline = nil
		self.bar.Visible = false
		self:_show(("RELAY x%d!"):format(links), ("+%d%% pay"):format(math.floor(links * perLink() * 100 + 0.5)), Theme.Colors.Purple, 4)
	elseif info.Event == "SetDown" then
		self.deadline = nil
		self.bar.Visible = false
		self:_show("GENTLE!", "A caught package lands Perfect", Theme.Colors.Success, 3)
	elseif info.Event == "End" then
		if links >= maxLinks() and info.Result == "Perfect" then
			self:celebrate(links)
		elseif links > 0 then
			self:_show(("COMBO x%d"):format(links), ("+%d%% pay"):format(math.floor(links * perLink() * 100 + 0.5)), Theme.Colors.Gold, 3)
		else
			self:_show("COMBO LOST", "Dropped it!", Theme.Colors.Danger, 2.5)
		end
	end
end

function ComboCounter:celebrate(links: number)
	self:_show(("MEGA RELAY x%d!"):format(links), "PERFECT!", Theme.Colors.Gold, 5)
	-- Simple burst of coloured confetti squares.
	local colors = { Theme.Colors.Gold, Theme.Colors.Purple, Theme.Colors.Secondary, Theme.Colors.Success, Theme.Colors.Danger }
	local rng = Random.new()
	for i = 1, 40 do
		local f = Util.create("Frame", {
			BackgroundColor3 = colors[(i % #colors) + 1],
			BorderSizePixel = 0,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.45),
			Size = UDim2.fromOffset(rng:NextInteger(8, 16), rng:NextInteger(8, 16)),
			Rotation = rng:NextInteger(0, 360),
			Parent = self.gui,
		})
		Util.tween(f, 1.6, {
			Position = UDim2.fromScale(rng:NextNumber(0.05, 0.95), rng:NextNumber(0.6, 1.1)),
			Rotation = rng:NextInteger(-720, 720),
			BackgroundTransparency = 1,
		}, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		task.delay(1.7, function()
			f:Destroy()
		end)
	end
end

function ComboCounter:announce(text: string, kind: string?)
	self.banner.BackgroundColor3 = if kind == "combo" then Theme.Colors.Purple else Theme.Colors.Gold
	self.bannerText.Text = (if kind == "legendary" then "✦ " else "🔁 ") .. text
	self.banner.Visible = true
	self.banner.Position = UDim2.new(0.5, 0, 0, -80)
	Util.tween(self.banner, 0.4, { Position = UDim2.new(0.5, 0, 0, 70) }, Enum.EasingStyle.Back)
	local token = {}
	self.bannerToken = token
	task.delay(5, function()
		if self.bannerToken == token then
			Util.tween(self.banner, 0.3, { Position = UDim2.new(0.5, 0, 0, -80) })
		end
	end)
end

return ComboCounter
