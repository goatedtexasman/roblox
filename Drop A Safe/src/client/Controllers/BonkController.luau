-- Getting hit by a pan or a falling safe: knocked over, dizzy sparkles, blur and a big word.
-- The server only sends Bonked to the player who was hit.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Remotes = require(game:GetService("ReplicatedStorage").Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Banner = require(script.Parent.Parent.UI.Banner)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local BonkController = {}
local player = Players.LocalPlayer
local latest = 0

local function dizzy(head, seconds)
	local stars = Burst.Emitter({
		Texture = Burst.Sparkle, Color = ColorSequence.new(Theme.Gold), LightEmission = 0.8, LightInfluence = 0,
		Size = NumberSequence.new(0.9, 0.2), Lifetime = NumberRange.new(0.5, 0.8), Speed = NumberRange.new(3, 5),
		SpreadAngle = Vector2.new(80, 80), RotSpeed = NumberRange.new(-200, 200), Rate = 18,
	})
	stars.Enabled = true
	stars.Parent = head
	task.delay(seconds, function()
		stars.Enabled = false
		task.wait(1)
		stars:Destroy()
	end)
end

local function onBonked(velocity, seconds)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or humanoid.Health <= 0 then
		return
	end
	latest += 1
	local mine = latest
	humanoid.PlatformStand = true
	root.AssemblyLinearVelocity = velocity

	CameraFx.Shake(1.5)
	CameraFx.Fov(-10)
	Sounds.Play(Sounds.Land, 1.5, 0.7)
	Sounds.Play(Sounds.Ouch, 1, 1.1)
	local head = character:FindFirstChild("Head")
	if head then
		dizzy(head, seconds)
	end
	local blur = Instance.new("BlurEffect")
	blur.Size = 18
	blur.Parent = Lighting
	TweenService:Create(blur, TweenInfo.new(seconds), { Size = 0 }):Play()

	task.delay(0.1, function()
		-- The server squashes the body only when a safe did it
		local height = humanoid:FindFirstChild("BodyHeightScale")
		if height and height.Value < 0.5 then
			Banner.Show("FLATTENED!", Theme.Red, 1.6, "Look out for the red circles")
		else
			Banner.Show("BONK!", Theme.Gold, 1.2)
		end
	end)

	task.wait(seconds)
	blur:Destroy()
	-- A later hit, or a respawn, owns the character now
	if mine == latest and humanoid.Parent and humanoid.Health > 0 then
		humanoid.PlatformStand = false
		humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
	end
end

function BonkController.Start()
	Remotes.Bonked.OnClientEvent:Connect(onBonked)
end

return BonkController
