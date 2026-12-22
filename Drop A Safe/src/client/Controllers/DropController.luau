-- The DROP button and the landing marker shown while hauling a safe.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Safes = require(Shared.Config.Safes)
local Luck = require(Shared.Util.Luck)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local ShopController = require(script.Parent.ShopController)

local DropController = {}
local player = Players.LocalPlayer
local PREDICT_EVERY = 1 / 30
local FLAT = CFrame.Angles(0, 0, math.rad(90))

local luckOf = {}
for _, tier in Safes do
	luckOf[tier.Id] = tier.Luck
end

-- Steps the same arc the server will throw the safe on. Returns where it lands and the fall
-- the server will count.
local function predict(root, params)
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude < 0.01 then
		return nil
	end
	look = look.Unit
	local position = root.Position + look * 4 + Vector3.new(0, 4, 0)
	local velocity = look * Tower.ThrowForward + Vector3.new(0, Tower.ThrowUp, 0)
	local dt = 0.06
	for _ = 1, 80 do
		local move = velocity * dt
		local hit = workspace:Raycast(position, move, params)
		if hit then
			return hit.Position, root.Position.Y - 3 - hit.Position.Y
		end
		position += move
		velocity -= Vector3.new(0, workspace.Gravity * dt, 0)
	end
	return nil
end

function DropController.Start()
	local screen = Theme.Screen("Drop", 2)
	local button = Theme.Button({ Name = "DropButton", Parent = screen, Text = "DROP!", BackgroundColor3 = Theme.Red, Visible = false, AnchorPoint = Vector2.new(0.5, 1) })
	local pulse = Theme.New("UIScale", { Parent = button })
	local info = Theme.Label({ Name = "Info", Parent = screen, Visible = false, AnchorPoint = Vector2.new(0.5, 1) })
	Layout.Bind(function()
		button.Text = "DROP!" .. Layout.Hint("F", "B")
		if Layout.Small then
			-- Between the thumbs, just above the hotbar
			button.Position, button.Size = UDim2.new(0.5, 0, 1, -70), UDim2.fromOffset(160, 50)
			info.Position, info.Size = UDim2.new(0.5, 0, 1, -124), UDim2.fromOffset(290, 22)
		else
			button.Position, button.Size = UDim2.new(0.5, 0, 1, -90), UDim2.fromOffset(230, 72)
			info.Position, info.Size = UDim2.new(0.5, 0, 1, -168), UDim2.fromOffset(420, 30)
		end
	end)

	local marker = Burst.Part({ Name = "LandingMarker", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.4, 10, 10), Material = Enum.Material.Neon, Transparency = 0.35 })
	marker.Parent = nil

	local lastDrop = 0
	local function drop()
		if player:GetAttribute("Carrying") == "Safe" and os.clock() - lastDrop > 0.4 then
			lastDrop = os.clock()
			Remotes.DropSafe:FireServer()
			Sounds.Play(Sounds.Jump, 0.8, 0.7)
			CameraFx.Fov(5)
		end
	end
	button.Activated:Connect(drop)
	UserInputService.InputBegan:Connect(function(input, handled)
		if handled then
			return
		end
		if input.KeyCode == Enum.KeyCode.F or (input.KeyCode == Enum.KeyCode.ButtonB and not ShopController.IsOpen()) then
			drop()
		end
	end)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }

	local model, parts, partsAt = nil, {}, 0
	local function carriedParts(character)
		local now = os.clock()
		if not model or model.Parent ~= character or model.Name ~= player:GetAttribute("CarryName") or now > partsAt then
			model, parts, partsAt = nil, {}, now + 0.5
			for _, child in character:GetChildren() do
				if child:IsA("Model") and child.Name == player:GetAttribute("CarryName") then
					model = child
					for _, part in child:GetDescendants() do
						if part:IsA("BasePart") then
							table.insert(parts, part)
						end
					end
				end
			end
		end
		return parts
	end

	local predictAt = 0
	local position, fall
	RunService.RenderStepped:Connect(function()
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local hauling = root ~= nil and player:GetAttribute("Carrying") == "Safe"
		button.Visible = hauling
		info.Visible = hauling
		if not hauling then
			marker.Parent = nil
			model, predictAt = nil, 0
			return
		end
		-- See through your own safe, or it blocks the camera. Other players still see it solid.
		-- Roblox's camera resets this, so it has to be set every frame.
		for _, part in carriedParts(character) do
			part.LocalTransparencyModifier = 0.65
		end

		local now = os.clock()
		if now >= predictAt then
			predictAt = now + PREDICT_EVERY
			position, fall = predict(root, params)
			local good = position ~= nil and fall >= Tower.MinSmashFall
			button.BackgroundColor3 = if good then Theme.Green else Theme.Grey
			marker.Parent = if position then workspace else nil
			if position then
				marker.CFrame = CFrame.new(position + Vector3.new(0, 0.2, 0)) * FLAT
				marker.Color = if good then Theme.Green else Theme.Red
			end
			if good then
				-- The server gives no credit for being above your best unlocked floor
				local best = Tower.Heights[player:GetAttribute("Lift") or 1]
				local counted = if best then math.min(fall, best + 15 - position.Y) else fall
				local luck = (luckOf[player:GetAttribute("CarryId")] or 1) * Luck.ForFall(counted) * (workspace:GetAttribute("LuckMultiplier") or 1)
				info.Text = string.format("%.1fx luck from here", luck)
				info.TextColor3 = Theme.Gold
			else
				info.Text = if root.Position.Y > Tower.MinSmashFall then "Face over the edge" else "Too low to smash. Take the lift up!"
				info.TextColor3 = Theme.White
			end
		end
		local ready = position ~= nil and fall >= Tower.MinSmashFall
		pulse.Scale = if ready then 1 + 0.04 * math.sin(now * 8) else 1
		local size = 10 + (if ready then math.sin(now * 6) else 0)
		marker.Size = Vector3.new(0.4, size, size)
	end)
end

return DropController
