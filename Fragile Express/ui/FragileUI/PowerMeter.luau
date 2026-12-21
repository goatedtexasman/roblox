--!nonstrict
-- PowerMeter screen: shown while the player operates a launcher.
-- ScreenGui name: "PowerMeter" (from the design doc).
--
-- Driven by the gameplay server's player attributes (LauncherSystem):
--   OperatingLauncher  string  LauncherId, "" when not operating -> show / hide
--   Charging           bool
--   ChargeStart        number  server time; power = LaunchMath.PowerAt(GetServerTimeNow() - ChargeStart)
--   LauncherReadyAt    number  server time the launcher can fire again (reload)
--   LaunchMode         string  "Package" | "Self"
-- Launcher model (tag "Launcher") attributes: LauncherId, Tier, Pitch.
--
-- Buttons send LaunchRequest: "Charge" on press, "Release" + GetServerTimeNow() on release,
-- "Mode" from the Package/Self toggle and "Exit" from Leave. These are the touch controls.
-- Keyboard / mouse / gamepad charge is bound by the gameplay LauncherController
-- (Mouse1, Space, R2; F/Y = Mode; X/B = Exit), and the meter follows it too because it
-- reads the attributes. Aim and the Trajectory Preview stay in LauncherController.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local GameConfig = require(script.Parent.GameConfig)

local PowerMeter = {}
PowerMeter.__index = PowerMeter

local player = Players.LocalPlayer

local function powerAt(elapsed: number): number
	local l = GameConfig.Launcher
	local t = math.max(elapsed, 0) / (l.MeterFillTime or 1.5)
	local phase = t % 2
	local raw = if phase <= 1 then phase else 2 - phase
	return math.max(raw, l.MinPower or 0)
end

local function powerColor(p: number): Color3
	if p < 0.5 then
		return Theme.Colors.Success:Lerp(Theme.Colors.Warning, p / 0.5)
	end
	return Theme.Colors.Warning:Lerp(Theme.Colors.Danger, (p - 0.5) / 0.5)
end

local function findLauncher(id: string): Model?
	for _, m in CollectionService:GetTagged("Launcher") do
		if m:GetAttribute("LauncherId") == id then
			return m
		end
	end
	return nil
end

function PowerMeter.new()
	local self = setmetatable({}, PowerMeter)
	local gui = Util.screenGui("PowerMeter", 3)
	gui.Enabled = false
	self.gui = gui

	local panel = Util.create("Frame", {
		Name = "Panel",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -12),
		Size = UDim2.fromOffset(400, 156),
		BackgroundColor3 = Theme.Colors.Panel,
		Parent = gui,
	}, { Util.corner(UDim.new(0, 18)), Util.stroke(4), Util.padding(10) })
	Util.autoScale(panel)
	self.panel = panel

	-- Top row: launcher name, angle
	self.nameLabel = Util.label({ Text = "Slingshot", TextSize = 22, Size = UDim2.new(0.6, 0, 0, 26), Parent = panel })
	self.angleLabel = Util.label({
		Text = "",
		TextSize = 22,
		TextXAlignment = Enum.TextXAlignment.Right,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.new(0.4, 0, 0, 26),
		Parent = panel,
	})

	-- Power bar
	local bar = Util.create("Frame", {
		Name = "PowerBar",
		BackgroundColor3 = Theme.Colors.PanelDark,
		Position = UDim2.fromOffset(0, 32),
		Size = UDim2.new(1, 0, 0, 32),
		Parent = panel,
	}, { Util.corner(UDim.new(0, 10)), Util.stroke(3) })
	self.fill = Util.create("Frame", { Name = "Fill", BackgroundColor3 = Theme.Colors.Success, Size = UDim2.fromScale(0, 1), Parent = bar }, { Util.corner(UDim.new(0, 10)) })
	for _, tick in { 0.25, 0.5, 0.75 } do
		Util.create("Frame", {
			BackgroundColor3 = Theme.Colors.Stroke,
			BackgroundTransparency = 0.4,
			BorderSizePixel = 0,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.fromScale(tick, 0),
			Size = UDim2.new(0, 2, 1, 0),
			ZIndex = 2,
			Parent = bar,
		})
	end
	self.powerText = Util.label({ Text = "0%", TextSize = 20, TextXAlignment = Enum.TextXAlignment.Center, Size = UDim2.fromScale(1, 1), ZIndex = 3, Parent = bar })

	-- Bottom row: Leave | Mode | LAUNCH
	self.leaveButton = Util.button({
		Name = "Leave",
		Text = "Leave",
		TextSize = 17,
		BackgroundColor3 = Theme.Colors.Danger,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.fromOffset(70, 64),
		Parent = panel,
	}, function()
		Remotes.fire(Remotes.Names.LaunchRequest, "Exit")
	end)
	self.modeButton = Util.button({
		Name = "Mode",
		Text = "📦\nPackage",
		TextSize = 14,
		BackgroundColor3 = Theme.Colors.Secondary,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, 78, 1, 0),
		Size = UDim2.fromOffset(84, 64),
		Parent = panel,
	}, function()
		local mode = if player:GetAttribute("LaunchMode") == "Self" then "Package" else "Self"
		Remotes.fire(Remotes.Names.LaunchRequest, "Mode", mode)
	end)

	self.launchButton = Util.create("TextButton", {
		Name = "Launch",
		AutoButtonColor = false,
		Text = "HOLD TO LAUNCH",
		Font = Theme.Font,
		TextSize = 22,
		TextWrapped = true,
		TextColor3 = Theme.Colors.Text,
		BackgroundColor3 = Theme.Colors.Primary,
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.fromScale(1, 1),
		Size = UDim2.new(1, -170, 0, 64),
		Parent = panel,
	}, {
		Util.corner(UDim.new(0, 14)),
		Util.stroke(3),
		Util.create("UIStroke", { Thickness = 2, Color = Theme.Colors.Stroke, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }),
	})
	self.launchScale = Util.create("UIScale", { Parent = self.launchButton })
	self.cooldownCover = Util.create("Frame", {
		Name = "Cooldown",
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.45,
		Size = UDim2.fromScale(0, 1),
		Visible = false,
		Parent = self.launchButton,
	}, { Util.corner(UDim.new(0, 14)) })

	self.visible = false
	self.power = 0
	self.localChargeStart = nil -- set on our own press so the meter moves before the server echoes
	self.activeInput = nil
	self.launcher = nil
	self.cooldownTotal = nil

	self.launchButton.InputBegan:Connect(function(input)
		local t = input.UserInputType
		if t == Enum.UserInputType.MouseButton1 or t == Enum.UserInputType.Touch then
			self.activeInput = input
			self:_press()
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		local active = self.activeInput
		if not active then
			return
		end
		if input == active or (active.UserInputType == Enum.UserInputType.MouseButton1 and input.UserInputType == Enum.UserInputType.MouseButton1) then
			self.activeInput = nil
			self:_releasePress()
		end
	end)

	player:GetAttributeChangedSignal("OperatingLauncher"):Connect(function()
		self:_refreshMounted()
	end)
	player:GetAttributeChangedSignal("LaunchMode"):Connect(function()
		self:_refreshMode()
	end)
	player:GetAttributeChangedSignal("LauncherReadyAt"):Connect(function()
		local readyAt = player:GetAttribute("LauncherReadyAt") or 0
		self.cooldownTotal = math.max(0.1, readyAt - workspace:GetServerTimeNow())
	end)
	player:GetAttributeChangedSignal("Charging"):Connect(function()
		if player:GetAttribute("Charging") then
			self.localChargeStart = nil -- server value takes over
		end
	end)

	RunService.RenderStepped:Connect(function()
		if self.visible then
			self:_update()
		end
	end)

	self:_refreshMounted()
	self:_refreshMode()
	return self
end

function PowerMeter:_refreshMounted()
	local id = player:GetAttribute("OperatingLauncher")
	local on = typeof(id) == "string" and id ~= ""
	if on == self.visible then
		return
	end
	self.visible = on
	self.gui:SetAttribute("Mounted", on)
	if on then
		self.launcher = findLauncher(id)
		local tier = self.launcher and self.launcher:GetAttribute("Tier") or "Slingshot"
		local def = GameConfig.LauncherTiers[tier]
		self.nameLabel.Text = if def then def.DisplayName else tostring(tier)
		self.gui.Enabled = true
		self.panel.Position = UDim2.new(0.5, 0, 1, 180)
		Util.tween(self.panel, 0.35, { Position = UDim2.new(0.5, 0, 1, -12) }, Enum.EasingStyle.Back)
	else
		self.launcher = nil
		self.activeInput = nil
		self.localChargeStart = nil
		self.gui.Enabled = false
	end
end

function PowerMeter:_refreshMode()
	local isSelf = player:GetAttribute("LaunchMode") == "Self"
	self.modeButton.Text = if isSelf then "🧍\nSelf" else "📦\nPackage"
	Util.setButtonColor(self.modeButton, if isSelf then Theme.Colors.Purple else Theme.Colors.Secondary)
end

function PowerMeter:_reloading(): number
	local readyAt = player:GetAttribute("LauncherReadyAt") or 0
	return readyAt - workspace:GetServerTimeNow()
end

function PowerMeter:_press()
	if not self.visible then
		return
	end
	Util.tween(self.launchScale, 0.08, { Scale = 0.94 })
	if self:_reloading() > 0 then
		return
	end
	self.localChargeStart = workspace:GetServerTimeNow()
	Remotes.fire(Remotes.Names.LaunchRequest, "Charge")
end

function PowerMeter:_releasePress()
	Util.tween(self.launchScale, 0.2, { Scale = 1 }, Enum.EasingStyle.Back)
	if not self.visible then
		return
	end
	if self.localChargeStart or player:GetAttribute("Charging") then
		Remotes.fire(Remotes.Names.LaunchRequest, "Release", workspace:GetServerTimeNow())
		self.localChargeStart = nil
		self.panel.Position = UDim2.new(0.5, 0, 1, -2)
		Util.tween(self.panel, 0.3, { Position = UDim2.new(0.5, 0, 1, -12) }, Enum.EasingStyle.Back)
	end
end

function PowerMeter:_update()
	local now = workspace:GetServerTimeNow()

	-- Angle from the launcher model (LauncherController aims it)
	local pitch = self.launcher and self.launcher:GetAttribute("Pitch")
	self.angleLabel.Text = if typeof(pitch) == "number" then ("📐 %d°"):format(math.floor(pitch + 0.5)) else ""

	-- Power meter
	local charging = player:GetAttribute("Charging") == true
	local start = if charging then player:GetAttribute("ChargeStart") else self.localChargeStart
	if (charging or self.localChargeStart) and typeof(start) == "number" then
		self.power = powerAt(now - start)
		self.launchButton.Text = "RELEASE!"
	else
		self.power = math.max(0, self.power - 1 / 30) -- drain after release
	end
	self.fill.Size = UDim2.fromScale(self.power, 1)
	self.fill.BackgroundColor3 = powerColor(self.power)
	self.powerText.Text = ("%d%%"):format(math.floor(self.power * 100 + 0.5))
	self.gui:SetAttribute("Power", self.power)

	-- Reload
	local left = self:_reloading()
	if left > 0 then
		self.cooldownCover.Visible = true
		self.cooldownCover.Size = UDim2.fromScale(math.clamp(left / (self.cooldownTotal or left), 0, 1), 1)
		self.launchButton.Text = ("RELOADING %.1fs"):format(left)
		self.launchButton.BackgroundColor3 = Theme.Colors.Disabled
	else
		self.cooldownCover.Visible = false
		self.launchButton.BackgroundColor3 = Theme.Colors.Primary
		if not (charging or self.localChargeStart) then
			self.launchButton.Text = "HOLD TO LAUNCH"
		end
	end
end

return PowerMeter
