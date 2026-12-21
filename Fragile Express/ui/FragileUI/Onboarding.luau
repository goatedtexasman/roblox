--!nonstrict
-- Onboarding: the no-text first launch (design doc OnboardingFlow, client side).
-- Driven by OnboardingStep from the server:
--   "Start"    { Target: Vector3, Launcher: Model }  camera behind the launcher facing the pad,
--              a pulsing ring on the pad, a bouncing arrow on the Launch button, glowing meter.
--   "Launched" camera follows the package (Custom), arrow and glow go away.
--   "Done"     { Board: Vector3? }  the ring goes, the camera pans to the Order Board and back.
-- ScreenGui name: "Onboarding".

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)

local Onboarding = {}
Onboarding.__index = Onboarding

local player = Players.LocalPlayer

function Onboarding.new()
	local self = setmetatable({}, Onboarding)
	self.gui = Util.screenGui("Onboarding", 9)
	self.arrow = Util.label({
		Name = "Arrow",
		Text = "⬇",
		TextSize = 64,
		TextColor3 = Theme.Colors.Gold,
		TextXAlignment = Enum.TextXAlignment.Center,
		AnchorPoint = Vector2.new(0.5, 1),
		Size = UDim2.fromOffset(80, 80),
		Visible = false,
		StrokeThickness = 4,
		Parent = self.gui,
	})
	self.conns = {}
	Remotes.on(Remotes.Names.OnboardingStep, function(step, info)
		info = info or {}
		if step == "Start" then
			self:start(info)
		elseif step == "Launched" then
			self:launched()
		elseif step == "Done" then
			self:done(info)
		end
	end)
	-- The server may have started onboarding before this UI loaded.
	task.defer(function()
		local target = player:GetAttribute("OnboardingTarget")
		if player:GetAttribute("Onboarding") and typeof(target) == "Vector3" and not self.ring then
			local launcher = nil
			local id = player:GetAttribute("OnboardingLauncher")
			for _, m in game:GetService("CollectionService"):GetTagged("Launcher") do
				if m:GetAttribute("LauncherId") == id then
					launcher = m
				end
			end
			self:start({ Target = target, Launcher = launcher })
		end
	end)
	return self
end

function Onboarding:_clearConns()
	for _, c in self.conns do
		c:Disconnect()
	end
	table.clear(self.conns)
end

function Onboarding:_makeRing(pos: Vector3)
	if self.ring then
		self.ring:Destroy()
	end
	local ring = Instance.new("Part")
	ring.Name = "OnboardingRing"
	ring.Shape = Enum.PartType.Cylinder
	ring.Anchored = true
	ring.CanCollide = false
	ring.CanQuery = false
	ring.CanTouch = false
	ring.Material = Enum.Material.Neon
	ring.Color = Theme.Colors.Gold
	ring.Transparency = 0.35
	ring.Size = Vector3.new(0.4, 14, 14)
	ring.CFrame = CFrame.new(pos + Vector3.new(0, 1.2, 0)) * CFrame.Angles(0, 0, math.rad(90))
	ring.Parent = workspace.CurrentCamera
	self.ring = ring
	TweenService:Create(ring, TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), {
		Size = Vector3.new(0.4, 20, 20),
		Transparency = 0.7,
	}):Play()
end

function Onboarding:start(info)
	self:_clearConns()
	if typeof(info.Target) == "Vector3" then
		self:_makeRing(info.Target)
	end

	-- Camera behind the launcher, looking down range at the pad.
	local camera = workspace.CurrentCamera
	local launcher = info.Launcher
	local base = launcher and (launcher.PrimaryPart or launcher:FindFirstChildWhichIsA("BasePart"))
	if base and typeof(info.Target) == "Vector3" then
		local flat = (info.Target - base.Position) * Vector3.new(1, 0, 1)
		local dir = if flat.Magnitude > 0.1 then flat.Unit else Vector3.new(0, 0, -1)
		local eye = base.Position - dir * 14 + Vector3.new(0, 9, 0)
		camera.CameraType = Enum.CameraType.Scriptable
		Util.tween(camera, 0.6, { CFrame = CFrame.lookAt(eye, info.Target) })
		self.cameraHeld = true
	end

	-- Arrow bouncing over the Launch button and a glow on the meter.
	local pg = player:WaitForChild("PlayerGui")
	local meter = pg:FindFirstChild("PowerMeter")
	local launchBtn = meter and meter:FindFirstChild("Launch", true)
	local bar = meter and meter:FindFirstChild("PowerBar", true)
	if bar and not bar:FindFirstChild("OnboardingGlow") then
		local glow = Instance.new("UIStroke")
		glow.Name = "OnboardingGlow"
		glow.Thickness = 5
		glow.Color = Theme.Colors.Gold
		glow.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		glow.Parent = bar
		self.glow = glow
	end
	local t = 0
	table.insert(self.conns, RunService.RenderStepped:Connect(function(dt)
		t += dt
		if self.glow then
			self.glow.Transparency = 0.5 + 0.5 * math.sin(t * 6)
		end
		if launchBtn and launchBtn:IsA("GuiObject") and launchBtn.Visible and launchBtn.AbsoluteSize.X > 0 then
			local p = launchBtn.AbsolutePosition
			local s = launchBtn.AbsoluteSize
			self.arrow.Visible = true
			self.arrow.Position = UDim2.fromOffset(p.X + s.X / 2, p.Y - 4 - math.abs(math.sin(t * 5)) * 18)
		else
			self.arrow.Visible = false
		end
	end))
end

function Onboarding:_restoreCamera()
	if self.cameraHeld then
		self.cameraHeld = false
		local camera = workspace.CurrentCamera
		camera.CameraType = Enum.CameraType.Custom
		local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if hum then
			camera.CameraSubject = hum
		end
	end
end

function Onboarding:launched()
	self:_clearConns()
	self.arrow.Visible = false
	if self.glow then
		self.glow:Destroy()
		self.glow = nil
	end
	self:_restoreCamera()
end

function Onboarding:done(info)
	self:launched()
	if self.ring then
		self.ring:Destroy()
		self.ring = nil
	end
	local camera = workspace.CurrentCamera
	if typeof(info.Board) == "Vector3" then
		local from = camera.CFrame
		camera.CameraType = Enum.CameraType.Scriptable
		self.cameraHeld = true
		local eye = info.Board + Vector3.new(0, 10, 22)
		Util.tween(camera, 1.2, { CFrame = CFrame.lookAt(eye, info.Board + Vector3.new(0, 4, 0)) }, Enum.EasingStyle.Quad)
		task.delay(2.6, function()
			Util.tween(camera, 0.6, { CFrame = from })
			task.wait(0.6)
			self:_restoreCamera()
		end)
	end
end

return Onboarding
