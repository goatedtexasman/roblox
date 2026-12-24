-- Talking to people on the airfield: their lines, and what they sell
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ProximityPromptService = game:GetService("ProximityPromptService")

local Config = require(ReplicatedStorage.Shared.Config)
local Story = require(ReplicatedStorage.Shared.Story)
local Looks = require(ReplicatedStorage.Shared.Looks)
local Upgrades = require(ReplicatedStorage.Shared.Upgrades)
local Stats = require(ReplicatedStorage.Shared.Stats)
local Helis = require(ReplicatedStorage.Shared.Helis)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local me = Players.LocalPlayer
local Talk = { levels = {}, paint = "rust", owned = { rust = true }, met = false }

local gui = Instance.new("ScreenGui")
gui.Name = "Talk"
gui.ResetOnSpawn = false
gui.Parent = me:WaitForChild("PlayerGui")

local function make(class, props, parent)
	local made = Instance.new(class)
	for key, value in props do
		made[key] = value
	end
	made.Parent = parent
	return made
end

local function words(class, props, parent)
	props.Font = props.Font or Enum.Font.GothamBold
	props.TextColor3 = Color3.new(1, 1, 1)
	props.BorderSizePixel = 0
	props.TextWrapped = true
	local made = make(class, props, parent)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, made)
	return made
end

local box = make("Frame", {
	Position = UDim2.new(0.5, 0, 1, -10), Size = UDim2.fromOffset(440, 100), AnchorPoint = Vector2.new(0.5, 1),
	BackgroundColor3 = Color3.fromRGB(35, 35, 45), BorderSizePixel = 0, Visible = false,
}, gui)
make("UICorner", {}, box)
local scale = make("UIScale", {}, box)

local who = words("TextLabel", {
	Position = UDim2.fromOffset(12, 6), Size = UDim2.fromOffset(300, 22), BackgroundTransparency = 1,
	TextSize = 18, TextXAlignment = Enum.TextXAlignment.Left,
}, box)
local line = words("TextLabel", {
	Position = UDim2.fromOffset(12, 30), Size = UDim2.fromOffset(416, 40), BackgroundTransparency = 1,
	TextSize = 15, Font = Enum.Font.Gotham, TextXAlignment = Enum.TextXAlignment.Left,
}, box)
local close = words("TextButton", {
	Position = UDim2.new(1, -8, 0, 6), Size = UDim2.fromOffset(60, 26), AnchorPoint = Vector2.new(1, 0),
	BackgroundColor3 = Color3.fromRGB(100, 100, 110), Text = "Bye", TextSize = 15,
}, box)
local list = make("Frame", { Position = UDim2.fromOffset(12, 74), BackgroundTransparency = 1 }, box)

local talkingTo, page

local function cash()
	local stats = me:FindFirstChild("leaderstats")
	return stats and stats.Cash.Value or 0
end

-- One thing on offer: a line of text with a button
local function offer(i, text, button, ready, press)
	local row = words("TextLabel", {
		Position = UDim2.fromOffset(0, (i - 1) * 34), Size = UDim2.fromOffset(310, 30), BackgroundColor3 = Color3.fromRGB(55, 55, 68),
		Text = text, TextSize = 14,
	}, list)
	local buy = words("TextButton", {
		Position = UDim2.fromOffset(318, 0), Size = UDim2.fromOffset(98, 30), Text = button, TextSize = 15,
		BackgroundColor3 = ready and Color3.fromRGB(60, 170, 80) or Color3.fromRGB(100, 100, 110),
	}, row)
	buy.Activated:Connect(press)
end

local function draw()
	if not talkingTo then
		box.Visible = false
		return
	end
	list:ClearAllChildren()
	local person = Story[talkingTo]
	who.Text = person.name
	line.Text = person.line
	local count = 0

	if talkingTo == "uncle" and not Talk.met then
		line.Text = person.intro[page]
		count = 1
		offer(1, `{page} of {#person.intro}`, page < #person.intro and "Next" or "Got it", true, function()
			if page < #person.intro then
				page += 1
				draw()
			else
				Talk.met = true
				Remotes.Met:FireServer()
				talkingTo = nil
				draw()
			end
		end)
	elseif talkingTo == "painter" then
		for _, paint in Looks.paints do
			count += 1
			local have = Talk.owned[paint.id]
			local label = Talk.paint == paint.id and "On" or have and "Wear" or `${paint.price}`
			offer(count, paint.name, label, have or cash() >= paint.price, function()
				Remotes.Paint:FireServer(paint.id)
			end)
		end
	else
		for _, upgrade in Upgrades do
			if upgrade.vendor == talkingTo then
				count += 1
				local level = Talk.levels[upgrade.id] or 0
				local cost = Stats.cost(upgrade, level, Talk.levels.heli)
				local text = `{upgrade.name} Lv {level}: {upgrade.about}`
				if upgrade.id == "strength" then
					local nextMagnet = Looks.magnets[level + 2]
					text = nextMagnet and `{Looks.magnets[level + 1][1]} > {nextMagnet[1]}` or Looks.magnets[level + 1][1]
				end
				offer(count, text, cost and `${cost}` or "MAX", cost ~= nil and cash() >= cost, function()
					Remotes.Buy:FireServer(upgrade.id)
				end)
			end
		end
		if talkingTo == "mechanic" then
			local tier = Talk.levels.heli or 0
			local nextHeli = Helis[tier + 2]
			who.Text = `{person.name}  |  {Helis[tier + 1].name}`
			count += 1
			if not nextHeli then
				offer(count, "That's the best chopper there is", "MAX", false, function() end)
			elseif Stats.maxed(Upgrades, Talk.levels) then
				offer(count, `New helicopter: {nextHeli.name}`, `${nextHeli.price}`, cash() >= nextHeli.price, function()
					Remotes.NewHeli:FireServer()
				end)
			else
				offer(count, `Max this one to unlock the {nextHeli.name}`, "Locked", false, function() end)
			end
		end
	end

	box.Size = UDim2.fromOffset(440, 78 + count * 34)
	local view = workspace.CurrentCamera.ViewportSize
	scale.Scale = math.min(1, (view.Y - 70) / (78 + count * 34), (view.X - 20) / 440)
	box.Visible = true
end

function Talk.close()
	talkingTo = nil
	draw()
end
close.Activated:Connect(Talk.close)

ProximityPromptService.PromptTriggered:Connect(function(prompt)
	local id = prompt.Parent:GetAttribute("Person")
	if id then
		talkingTo, page = id, 1
		draw()
	end
end)

-- Walking off ends the chat
task.spawn(function()
	while true do
		task.wait(0.5)
		local root = me.Character and me.Character.PrimaryPart
		local at = talkingTo and Config.People[talkingTo]
		if at and (not root or Vector2.new(root.Position.X - at[1], root.Position.Z - at[2]).Magnitude > Config.TalkRange) then
			Talk.close()
		end
	end
end)

Remotes.Profile.OnClientEvent:Connect(function(profile)
	Talk.levels, Talk.paint, Talk.owned = profile.levels, profile.paint, profile.owned
	Talk.met = Talk.met or profile.met
	if not Talk.watching then
		Talk.watching = true
		me:WaitForChild("leaderstats").Cash.Changed:Connect(draw)
	end
	draw()
end)

return Talk
