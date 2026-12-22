-- Lucky Minute: a banner, a golden screen edge and gold sparkles raining around the camera.
-- Follows the LuckyEndsAt attribute, so it also works for players who join halfway through.
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Parent.UI.Theme)
local Banner = require(script.Parent.Parent.UI.Banner)
local Edge = require(script.Parent.Parent.UI.Edge)
local Layout = require(script.Parent.Parent.UI.Layout)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local LuckyController = {}

function LuckyController.Start()
	local edge = Edge.New("LuckyEdge", Theme.Gold)
	local tint = Instance.new("ColorCorrectionEffect")
	tint.Name = "LuckyTint"
	tint.Parent = Lighting
	local cloud = Burst.Part({ Name = "LuckyRain", Transparency = 1, Size = Vector3.new(80, 1, 80) })
	local rain = Burst.Emitter({
		Texture = Burst.Sparkle, Color = ColorSequence.new(Color3.fromRGB(255, 235, 140), Theme.Gold), LightEmission = 1, LightInfluence = 0,
		Size = NumberSequence.new(0.9, 0.3), Transparency = NumberSequence.new(0, 1), Lifetime = NumberRange.new(2.5, 3.5),
		Speed = NumberRange.new(10, 16), EmissionDirection = Enum.NormalId.Bottom, RotSpeed = NumberRange.new(-120, 120),
	})
	rain.Parent = cloud

	local wasLucky = false
	while true do
		local now = workspace:GetServerTimeNow()
		local ends = workspace:GetAttribute("LuckyEndsAt")
		local lucky = ends ~= nil and ends > now
		if lucky ~= wasLucky then
			wasLucky = lucky
			rain.Rate = if Layout.Touch then 14 else 40
			rain.Enabled = lucky
			TweenService:Create(tint, TweenInfo.new(1), {
				TintColor = if lucky then Color3.fromRGB(255, 246, 215) else Color3.new(1, 1, 1), Saturation = if lucky then 0.12 else 0,
			}):Play()
			if lucky then
				local times = workspace:GetAttribute("LuckMultiplier") or 2
				Banner.Show("LUCKY MINUTE!", Theme.Gold, 2.6, string.format("Every safe is %gx luckier. Get dropping!", times))
				CameraFx.Fov(8)
				Sounds.Chime(8, 1.2)
			else
				edge:Flash(0.6, 0.3)
			end
		end
		if lucky then
			local camera = workspace.CurrentCamera
			if camera then
				cloud.Position = camera.CFrame.Position + camera.CFrame.LookVector * Vector3.new(25, 0, 25) + Vector3.new(0, 24, 0)
			end
			edge:SetStrength(0.3 + 0.12 * math.sin(now * 3))
		end
		task.wait(if lucky then 0.05 else 0.25)
	end
end

return LuckyController
