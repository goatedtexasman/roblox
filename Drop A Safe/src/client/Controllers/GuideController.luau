-- One line telling the player what to do next, and a beam pointing at it.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Safes = require(Shared.Config.Safes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local AlertController = require(script.Parent.AlertController)

local GuideController = {}
local player = Players.LocalPlayer
local GREEN = ColorSequence.new(Color3.fromRGB(90, 255, 140))
local RED = ColorSequence.new(Color3.fromRGB(255, 70, 70))

local function myGroundLoot()
	for _, model in workspace.GroundLoot:GetChildren() do
		-- DroppedBy is loot that was knocked out of your hands
		local mine = model:GetAttribute("OwnerId") == player.UserId or model:GetAttribute("DroppedBy") == player.UserId
		if mine and model.PrimaryPart then
			return model
		end
	end
	return nil
end

local function baseIsFull(plot)
	local count = 0
	for _, child in plot:GetChildren() do
		if child:IsA("Model") and child:GetAttribute("OwnerId") then
			count += 1
		end
	end
	return count >= (player:GetAttribute("Slots") or math.huge)
end

-- Returns the text, the part to point at (or nil) and whether it is bad news
local function currentStep(map, root)
	local carrying = player:GetAttribute("Carrying")
	local plot = map.Plots:FindFirstChild(player:GetAttribute("Plot") or "")
	if carrying == "Loot" then
		if plot and baseIsFull(plot) then
			return "Your base is full! Sell something or buy a pedestal.", plot.PrimaryPart
		end
		return "Carry your " .. (player:GetAttribute("CarryName") or "loot") .. " to your base!", plot and plot.PrimaryPart
	elseif carrying == "Safe" then
		local floor = 0
		for i, height in Tower.Heights do
			if root.Position.Y > height - 2 then
				floor = i
			end
		end
		if floor < (player:GetAttribute("Lift") or 1) then
			return "Take the lift up. Higher drops are luckier!", map.Tower:FindFirstChild("Lift" .. floor)
		end
		return "Face over the edge and DROP it!", nil
	end
	local thiefRoot, thief = AlertController.ThiefRoot()
	if thiefRoot then
		return "Bonk " .. thief.DisplayName .. " with your pan to get your loot back!", thiefRoot, true
	end
	local loot = myGroundLoot()
	if loot then
		local left = math.ceil((loot:GetAttribute("FreeAt") or 0) - workspace:GetServerTimeNow())
		return if left > 0 then string.format("Grab your loot! Only yours for %d more", left) else "Grab your loot before someone else does!", loot.PrimaryPart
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
	local label = Theme.Label({ Name = "Step", Parent = screen, AnchorPoint = Vector2.new(0.5, 0) })
	Layout.Bind(function()
		if Layout.Small then
			-- Between the cash and the Upgrades button
			label.Position, label.Size = UDim2.new(0.5, 0, 0, 4), UDim2.new(1, -350, 0, 26)
		else
			label.Position, label.Size = UDim2.new(0.5, 0, 0, 62), UDim2.new(0.7, 0, 0, 36)
		end
	end)

	local to = Instance.new("Attachment")
	to.Parent = workspace.Terrain
	local beam = Instance.new("Beam")
	beam.Attachment1 = to
	beam.Width0, beam.Width1 = 0.6, 1.4
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Color = GREEN
	beam.Transparency = NumberSequence.new(0.35)
	beam.Segments = 1
	beam.Enabled = false
	beam.Parent = workspace.Terrain

	local map = workspace:WaitForChild("Map")
	for _, name in { "Plots", "Tower", "Yard" } do
		map:WaitForChild(name)
	end
	workspace:WaitForChild("GroundLoot")
	local from
	while true do
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if root then
			-- The old one is destroyed along with the old character, so each life needs its own
			if not from or from.Parent ~= root then
				from = Instance.new("Attachment")
				from.Name = "GuideFrom"
				from.Parent = root
				beam.Attachment0 = from
			end
			local text, target, urgent = currentStep(map, root)
			label.Text = text
			label.TextColor3 = if urgent then Theme.Red else Theme.White
			beam.Color = if urgent then RED else GREEN
			beam.Enabled = target ~= nil
			if target then
				to.WorldPosition = target:GetPivot().Position + Vector3.new(0, 2, 0)
			end
		else
			beam.Enabled = false
		end
		task.wait(0.1)
	end
end

return GuideController
