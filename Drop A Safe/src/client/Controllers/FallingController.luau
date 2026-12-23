-- Safes in the air: a red circle where each will land, a trail, a rush of wind, and a warning
-- if one is about to land on you.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Safes = require(Shared.Config.Safes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Banner = require(script.Parent.Parent.UI.Banner)
local Burst = require(script.Parent.Parent.Effects.Burst)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local FallingController = {}
local player = Players.LocalPlayer
local FLAT = CFrame.Angles(0, 0, math.rad(90))
local WARN_RADIUS = 9

local colorOf = {}
for _, tier in Safes do
	colorOf[tier.Name] = tier.Color
end

-- Everything hung on the safe itself goes away with it. Your own safe can't hit you, so it starts
-- out as already warned about.
local function dress(safe, root)
	local color = colorOf[safe.Name] or Theme.White
	local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
	top.Position, bottom.Position = Vector3.new(0, 2.2, 0), Vector3.new(0, -2.2, 0)
	top.Parent, bottom.Parent = root, root
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = top, bottom
	trail.FaceCamera = true
	trail.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
	trail.Transparency = NumberSequence.new(0.35, 1)
	trail.WidthScale = NumberSequence.new(1, 0.1)
	trail.Lifetime = 0.45
	trail.LightEmission = 0.6
	trail.LightInfluence = 0
	trail.Parent = root
	local puffs = Burst.Emitter({
		Texture = Burst.Smoke, Color = ColorSequence.new(Color3.fromRGB(235, 240, 245)), Size = NumberSequence.new(2.5, 6),
		Transparency = NumberSequence.new(0.6, 1), Lifetime = NumberRange.new(0.5, 0.8), Speed = NumberRange.new(0, 3),
		SpreadAngle = Vector2.new(180, 180), Rotation = NumberRange.new(0, 360), Rate = 40 * Burst.Detail(root.Position),
	})
	puffs.Enabled = true
	puffs.Parent = root
	local wind = Sounds.New("Wind", root, 0)
	wind.Looped = true
	wind.RollOffMaxDistance = 350
	wind:Play()
	Sounds.New("Whistle", root, if safe:GetAttribute("DroppedBy") == player.UserId then 0.5 else 1):Play()

	local shadow = Burst.Part({ Name = "SafeShadow", Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Color = Theme.Red, Transparency = 1 })
	local mine = safe:GetAttribute("DroppedBy") == player.UserId
	return { Root = root, Wind = wind, Shadow = shadow, Mine = mine, Warned = mine }
end

local function update(state, params, me)
	local root = state.Root
	local speed = root.AssemblyLinearVelocity.Magnitude
	-- The cutscene camera rides right next to your own safe, so its wind is turned down
	local close = if state.Mine and player:GetAttribute("Cutscene") then 0.35 else 1
	state.Wind.Volume = math.clamp(speed / 200, 0, 1) * Sounds.List.Wind.Volume * close
	state.Wind.PlaybackSpeed = 0.8 + math.clamp(speed / 400, 0, 1)

	local hit = workspace:Raycast(root.Position, Vector3.new(0, -900, 0), params)
	local shadow = state.Shadow
	if not hit then
		shadow.Transparency = 1
		return
	end
	local height = root.Position.Y - hit.Position.Y
	local size = 7 + math.min(height / 12, 30)
	-- Blinks faster as the safe gets closer
	shadow.Transparency = 0.35 + 0.25 * math.sin(os.clock() * (if height < 120 then 30 else 12))
	shadow.Size = Vector3.new(0.3, size, size)
	shadow.CFrame = CFrame.new(hit.Position + Vector3.new(0, 0.15, 0)) * FLAT
	if not state.Warned and me and root.AssemblyLinearVelocity.Y < -20 and height > 25 and (me.Position - hit.Position).Magnitude < WARN_RADIUS then
		state.Warned = true
		Banner.Stamp("LOOK UP!", Theme.Red, 0.8)
		Sounds.Cue("LookUp")
	end
end

function FallingController.Start()
	local active = workspace:WaitForChild("ActiveSafes")
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }

	local states = {}
	RunService.RenderStepped:Connect(function()
		for safe, state in states do
			if safe.Parent ~= active or not state.Root.Parent then
				state.Shadow:Destroy()
				states[safe] = nil
			end
		end
		local me = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		for _, safe in active:GetChildren() do
			local root = safe:GetAttribute("Falling") and safe.PrimaryPart
			if root then
				if not states[safe] then
					states[safe] = dress(safe, root)
				end
				update(states[safe], params, me)
			end
		end
	end)
end

return FallingController
