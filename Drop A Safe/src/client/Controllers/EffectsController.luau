-- Everything that makes a smash feel good: debris, shockwave, camera shake, loot reveal,
-- shadows under falling safes, and getting bonked.
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)

local EffectsController = {}
local player = Players.LocalPlayer
local rng = Random.new()
local shake = 0

local function effectPart(props)
	local p = Instance.new("Part")
	p.CanQuery, p.CanTouch, p.CastShadow = false, false, false
	for key, value in props do
		p[key] = value
	end
	p.Parent = workspace
	return p
end

local function sound(position, id, volume, speed)
	local holder = effectPart({ Anchored = true, CanCollide = false, Transparency = 1, Size = Vector3.one, Position = position })
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.PlaybackSpeed = speed
	s.RollOffMaxDistance = 700
	s.RollOffMinDistance = 40
	s.Parent = holder
	s:Play()
	Debris:AddItem(holder, 4)
end

local function chunks(position, count, color, material, power)
	for _ = 1, count do
		local size = rng:NextNumber(0.7, 2.2)
		local chunk = effectPart({
			Size = Vector3.new(size, size * rng:NextNumber(0.4, 1), size), Color = color, Material = material,
			CFrame = CFrame.new(position + Vector3.new(rng:NextNumber(-2, 2), rng:NextNumber(1, 4), rng:NextNumber(-2, 2))) * CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0),
		})
		chunk.AssemblyLinearVelocity = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(0.6, 1.6), rng:NextNumber(-1, 1)) * power
		chunk.AssemblyAngularVelocity = Vector3.new(rng:NextNumber(-20, 20), rng:NextNumber(-20, 20), rng:NextNumber(-20, 20))
		TweenService:Create(chunk, TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 2.2), { Size = Vector3.one * 0.05 }):Play()
		Debris:AddItem(chunk, 3)
	end
end

local function shockwave(position, radius)
	local ring = effectPart({
		Shape = Enum.PartType.Cylinder, Anchored = true, CanCollide = false, Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 240, 200),
		Size = Vector3.new(0.6, 4, 4), CFrame = CFrame.new(position + Vector3.new(0, 0.5, 0)) * CFrame.Angles(0, 0, math.rad(90)), Transparency = 0.2,
	})
	TweenService:Create(ring, TweenInfo.new(0.45, Enum.EasingStyle.Quad), { Size = Vector3.new(0.1, radius * 2, radius * 2), Transparency = 1 }):Play()
	Debris:AddItem(ring, 0.5)
end

local function reveal(screen, item, luck)
	local rarity = LootConfig.RarityById[item.Rarity]
	local frame = Theme.New("Frame", { Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.36), Size = UDim2.fromOffset(460, 130) })
	local scale = Theme.New("UIScale", { Parent = frame, Scale = 0.2 })
	Theme.Label({ Parent = frame, Text = string.upper(item.Rarity) .. "!", TextColor3 = rarity.Color, Size = UDim2.fromScale(1, 0.5) })
	Theme.Label({ Parent = frame, Text = item.Name, Position = UDim2.fromScale(0, 0.48), Size = UDim2.fromScale(1, 0.32) })
	Theme.Label({ Parent = frame, Text = string.format("%.1fx luck. Go grab it!", luck), TextColor3 = Theme.Gold, Position = UDim2.fromScale(0, 0.8), Size = UDim2.fromScale(1, 0.2) })
	TweenService:Create(scale, TweenInfo.new(0.35, Enum.EasingStyle.Back), { Scale = 1 }):Play()
	task.wait(2.4)
	TweenService:Create(scale, TweenInfo.new(0.2), { Scale = 0 }):Play()
	task.wait(0.2)
	frame:Destroy()
end

local function onSmashed(screen, info)
	local tier = Safes[1]
	for _, candidate in Safes do
		if candidate.Id == info.SafeId then
			tier = candidate
		end
	end
	local power = 25 + math.min(info.Fall, 600) / 10
	chunks(info.Position, 16, tier.Color, tier.Material, power)
	chunks(info.Position, 8, Color3.fromRGB(165, 170, 180), Enum.Material.Concrete, power * 0.8)
	for _, position in info.Wrecked do
		chunks(position, 8, Color3.fromHSV(rng:NextNumber(), 0.5, 0.9), Enum.Material.Metal, power)
	end
	shockwave(info.Position, 12 + math.min(info.Fall, 600) / 15)
	sound(info.Position, "rbxasset://sounds/impact_explosion_03.mp3", 1.5, 0.55)
	sound(info.Position, "rbxasset://sounds/impact_explosion_03.mp3", 1.2, rng:NextNumber(0.9, 1.1))
	local distance = (workspace.CurrentCamera.CFrame.Position - info.Position).Magnitude
	shake = math.max(shake, math.clamp(2.2 - distance / 250, 0.15, 2) * (0.5 + math.min(info.Fall, 600) / 600))
	if info.OwnerId == player.UserId and info.LootId then
		sound(info.Position, "rbxasset://sounds/volume_slider.ogg", 2, 1)
		reveal(screen, LootConfig.ById[info.LootId], info.Luck)
	end
end

local function onBonked(velocity, seconds)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root then
		return
	end
	shake = math.max(shake, 1.5)
	humanoid.PlatformStand = true
	root.AssemblyLinearVelocity = velocity
	task.wait(seconds)
	humanoid.PlatformStand = false
	humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
end

function EffectsController.Start()
	local screen = Theme.Screen("Effects", 3)
	Remotes.Smashed.OnClientEvent:Connect(function(info)
		onSmashed(screen, info)
	end)
	Remotes.Bonked.OnClientEvent:Connect(onBonked)

	-- After the camera script, so the offset is not overwritten
	RunService:BindToRenderStep("SmashShake", Enum.RenderPriority.Camera.Value + 1, function(dt)
		if shake > 0.01 then
			local camera = workspace.CurrentCamera
			camera.CFrame *= CFrame.new(rng:NextNumber(-1, 1) * shake, rng:NextNumber(-1, 1) * shake, 0)
			shake *= math.exp(-6 * dt)
		end
	end)

	-- Red warning circle under every falling safe
	local shadows = {}
	local active = workspace:WaitForChild("ActiveSafes")
	RunService.RenderStepped:Connect(function()
		for safe, shadow in shadows do
			if safe.Parent ~= active or not safe.PrimaryPart then
				shadow:Destroy()
				shadows[safe] = nil
			end
		end
		for _, safe in active:GetChildren() do
			local root = safe:GetAttribute("Falling") and safe.PrimaryPart
			if root then
				local params = RaycastParams.new()
				params.FilterType = Enum.RaycastFilterType.Include
				params.FilterDescendantsInstances = { workspace.Map }
				local hit = workspace:Raycast(root.Position, Vector3.new(0, -900, 0), params)
				if hit then
					local shadow = shadows[safe]
					if not shadow then
						shadow = effectPart({ Name = "SafeShadow", Shape = Enum.PartType.Cylinder, Anchored = true, CanCollide = false, Material = Enum.Material.Neon, Color = Theme.Red, Transparency = 0.4 })
						shadows[safe] = shadow
					end
					local size = 7 + math.min((root.Position.Y - hit.Position.Y) / 12, 30)
					shadow.Size = Vector3.new(0.3, size, size)
					shadow.CFrame = CFrame.new(hit.Position + Vector3.new(0, 0.15, 0)) * CFrame.Angles(0, 0, math.rad(90))
				end
			end
		end
	end)
end

return EffectsController
