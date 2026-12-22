-- One line telling the player what to do next, and a beam pointing at it.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Safes = require(Shared.Config.Safes)
local Theme = require(script.Parent.Parent.UI.Theme)

local GuideController = {}
local player = Players.LocalPlayer

local function myGroundLoot()
	for _, model in workspace.GroundLoot:GetChildren() do
		if model:GetAttribute("OwnerId") == player.UserId and model.PrimaryPart then
			return model.PrimaryPart
		end
	end
	return nil
end

local function currentStep(map, root)
	local carrying = player:GetAttribute("Carrying")
	local plot = map.Plots:FindFirstChild(player:GetAttribute("Plot") or "")
	if carrying == "Loot" then
		return "Carry your " .. (player:GetAttribute("CarryName") or "loot") .. " to your base!", plot and plot.PrimaryPart
	elseif carrying == "Safe" then
		local floor = 0
		for i, height in Tower.Heights do
			if root.Position.Y > height - 2 then
				floor = i
			end
		end
		local best = player:GetAttribute("Lift") or 1
		if floor < best then
			return "Take the lift up. Higher drops are luckier!", map.Tower["Lift" .. floor]
		end
		return "Face over the edge and DROP it!", nil
	end
	local loot = myGroundLoot()
	if loot then
		return "Jump down and grab your loot before someone else does!", loot
	end
	local cash = player:GetAttribute("Cash") or 0
	local best = Safes[1]
	for _, tier in Safes do
		if cash >= tier.Cost then
			best = tier
		end
	end
	return "Grab a safe", map.Yard:FindFirstChild(best.Id)
end

function GuideController.Start()
	local screen = Theme.Screen("Guide", 1)
	local label = Theme.Label({ Name = "Step", Parent = screen, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 62), Size = UDim2.new(0.7, 0, 0, 36) })

	local from = Instance.new("Attachment")
	local to = Instance.new("Attachment")
	to.Parent = workspace.Terrain
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = from, to
	beam.Width0, beam.Width1 = 0.6, 1.4
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Color = ColorSequence.new(Color3.fromRGB(90, 255, 140))
	beam.Transparency = NumberSequence.new(0.35)
	beam.Segments = 1
	beam.Parent = workspace.Terrain

	local map = workspace:WaitForChild("Map")
	workspace:WaitForChild("GroundLoot")
	while true do
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if root then
			if from.Parent ~= root then
				from.Parent = root
			end
			local text, target = currentStep(map, root)
			label.Text = text
			beam.Enabled = target ~= nil
			if target then
				to.WorldPosition = target.Position + Vector3.new(0, 2, 0)
			end
		else
			beam.Enabled = false
		end
		task.wait(0.15)
	end
end

return GuideController
