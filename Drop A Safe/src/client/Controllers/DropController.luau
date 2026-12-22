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

local DropController = {}
local player = Players.LocalPlayer

-- Steps the same arc the server will throw the safe on
local function predict(root)
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude < 0.01 then
		return nil
	end
	look = look.Unit
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }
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
	local button = Theme.Button({
		Name = "DropButton", Parent = screen, Text = "DROP! (F)", BackgroundColor3 = Theme.Red, Visible = false,
		AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -90), Size = UDim2.fromOffset(230, 72),
	})
	local info = Theme.Label({ Name = "Info", Parent = screen, Visible = false, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -168), Size = UDim2.fromOffset(420, 30) })

	local marker = Instance.new("Part")
	marker.Name = "LandingMarker"
	marker.Shape = Enum.PartType.Cylinder
	marker.Size = Vector3.new(0.4, 10, 10)
	marker.Anchored = true
	marker.CanCollide, marker.CanQuery, marker.CanTouch, marker.CastShadow = false, false, false, false
	marker.Material = Enum.Material.Neon
	marker.Transparency = 0.35

	local function drop()
		if player:GetAttribute("Carrying") == "Safe" then
			Remotes.DropSafe:FireServer()
		end
	end
	button.Activated:Connect(drop)
	UserInputService.InputBegan:Connect(function(input, handled)
		if not handled and (input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonB) then
			drop()
		end
	end)

	RunService.RenderStepped:Connect(function()
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		local hauling = root ~= nil and player:GetAttribute("Carrying") == "Safe"
		local position, fall
		if hauling then
			-- See through your own safe, or it blocks the camera. Other players still see it solid.
			for _, part in player.Character:GetDescendants() do
				if part:IsA("BasePart") and part.Parent.Name == player:GetAttribute("CarryName") then
					part.LocalTransparencyModifier = 0.65
				end
			end
			position, fall = predict(root)
		end
		local good = position ~= nil and fall >= Tower.MinSmashFall
		button.Visible = hauling
		info.Visible = hauling
		marker.Parent = if position then workspace else nil
		if not hauling then
			return
		end
		button.BackgroundColor3 = if good then Theme.Green else Theme.Grey
		if position then
			marker.CFrame = CFrame.new(position + Vector3.new(0, 0.2, 0)) * CFrame.Angles(0, 0, math.rad(90))
			marker.Color = if good then Theme.Green else Theme.Red
		end
		if good then
			local tierLuck = 1
			for _, tier in Safes do
				if tier.Id == player:GetAttribute("CarryId") then
					tierLuck = tier.Luck
				end
			end
			info.Text = string.format("%.1fx luck from here", tierLuck * Luck.ForFall(fall) * (workspace:GetAttribute("LuckMultiplier") or 1))
		else
			info.Text = if root.Position.Y > Tower.MinSmashFall then "Face over the edge" else "Too low to smash. Take the lift up!"
		end
	end)
end

return DropController
