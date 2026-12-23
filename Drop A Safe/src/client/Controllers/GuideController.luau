-- One line telling the player what to do next, and a beam pointing at it.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Safes = require(Shared.Config.Safes)
local LootConfig = require(Shared.Config.Loot)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)
local AlertController = require(script.Parent.AlertController)

local GuideController = {}
local player = Players.LocalPlayer
local GREEN = ColorSequence.new(Color3.fromRGB(90, 255, 140))
local RED = ColorSequence.new(Color3.fromRGB(255, 70, 70))

local incomeOf = {} -- by item name, which is what loot models are called
for _, item in LootConfig.Items do
	incomeOf[item.Name] = item.Income
end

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

-- The loot in your base worth the least, which is the one to sell
local function lowestEarner(plot)
	local worst, least
	for _, child in plot:GetChildren() do
		local income = child:IsA("Model") and child:GetAttribute("OwnerId") == player.UserId and incomeOf[child.Name]
		if income and child.PrimaryPart and (not least or income < least) then
			worst, least = child, income
		end
	end
	return worst
end

-- Returns the text, the part to point at (or nil) and whether it is bad news
local function currentStep(map, root)
	local carrying = player:GetAttribute("Carrying")
	local plot = map.Plots:FindFirstChild(player:GetAttribute("Plot") or "")
	if carrying == "Loot" then
		if plot and baseIsFull(plot) then
			local worst = lowestEarner(plot)
			if worst then
				return (if Layout.Small then "SELL " else "BASE FULL. SELL ") .. string.upper(worst.Name), worst.PrimaryPart
			end
			return "BASE FULL. SELL ONE", plot.PrimaryPart
		end
		return "TAKE IT HOME", plot and plot.PrimaryPart
	elseif carrying == "Safe" then
		local floor = 0
		for i, height in Tower.Heights do
			if root.Position.Y > height - 2 then
				floor = i
			end
		end
		if floor < (player:GetAttribute("Lift") or 1) then
			return "RIDE THE LIFT", map.Tower:FindFirstChild("Lift" .. floor)
		end
		return "DROP IT ON A CAR FOR CASH", nil
	end
	local thiefRoot, thief = AlertController.ThiefRoot()
	if thiefRoot then
		return "BONK " .. string.upper(thief.DisplayName), thiefRoot, true
	end
	local loot = myGroundLoot()
	if loot then
		local left = math.ceil((loot:GetAttribute("FreeAt") or 0) - workspace:GetServerTimeNow())
		return if left > 0 then string.format("GRAB YOUR LOOT  %ds", left) else "GRAB YOUR LOOT", loot.PrimaryPart
	end
	local cash = player:GetAttribute("Cash") or 0
	local best = Safes[1]
	for _, tier in Safes do
		if cash >= tier.Cost then
			best = tier
		end
	end
	return "GRAB A SAFE", map.Yard:FindFirstChild(best.Id)
end

function GuideController.Start()
	local screen = Theme.Screen("Guide", 1)
	-- A small sign, as wide as its words
	local board = Sign.Board({ Name = "Step", Parent = screen, AnchorPoint = Vector2.new(0.5, 0), AutomaticSize = Enum.AutomaticSize.X, ClipsDescendants = true })
	local limit = Theme.New("UISizeConstraint", { Parent = board })
	local label = Theme.Text({ Name = "Text", Parent = board, FontFace = Theme.Font, AutomaticSize = Enum.AutomaticSize.X, Size = UDim2.fromScale(0, 1) })
	local padding = Theme.New("UIPadding", { Parent = label })
	local tape = Sign.Hazard({ Name = "Tape", Parent = board }, 1, 2)
	Layout.Bind(function()
		local small = Layout.Small
		local height = if small then 28 else 46
		-- On phones it sits between the cash and the Upgrades button
		board.Position, board.Size = UDim2.new(0.5, if small then 16 else 0, 0, if small then 6 else 14), UDim2.fromOffset(0, height)
		limit.MaxSize = Vector2.new(if small then 330 else 700, height)
		tape.Size = UDim2.new(0, height / 2, 1, 0)
		label.TextSize = if small then 20 else 34
		padding.PaddingLeft, padding.PaddingRight = UDim.new(0, height / 2 + (if small then 8 else 14)), UDim.new(0, if small then 10 else 18)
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
			board.BackgroundColor3 = if urgent then Color3.fromRGB(200, 45, 55) else Theme.Board
			beam.Color = if urgent then RED else GREEN
			beam.Enabled = target ~= nil and not player:GetAttribute("Cutscene")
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
