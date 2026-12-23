-- The CODES tab, everything that is free: a safe front to type a promo code into, inviting friends
-- with one light per friend who came, and turning on update alerts.
local ExperienceNotificationService = game:GetService("ExperienceNotificationService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Friends)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Sign = require(script.Parent.Parent.UI.Sign)
local InviteController = require(script.Parent.Parent.Controllers.InviteController)

local CodesPage = {}
local player = Players.LocalPlayer
local GAP = 8
local ANSWER_SECONDS = 3 -- give up waiting for the server after this

-- A strip with words on the left and one button on the right
local function strip(parent, order, name, title, button)
	local row = Theme.New("Frame", { Name = name, Parent = parent, LayoutOrder = order, Visible = false, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
	return {
		Frame = row,
		Title = Theme.Text({ Name = "Title", Parent = row, FontFace = Theme.Font, Text = title, TextColor3 = Theme.Gold }),
		Line = Theme.Text({ Name = "Line", Parent = row, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top }),
		Button = Theme.Button({ Name = "Go", Parent = row, Text = button, AnchorPoint = Vector2.new(1, 0.5) }),
	}
end

function CodesPage.New(parent)
	local frame = Theme.New("Frame", { Name = "Codes", Parent = parent, Visible = false, BackgroundTransparency = 1 }, {
		Theme.New("UIListLayout", { Padding = UDim.new(0, GAP), SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local page = { Frame = frame }
	local small = false

	-- The safe: steel, a dial and a slot for the code
	local safe = Theme.New("Frame", { Name = "Safe", Parent = frame, LayoutOrder = 1, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0 }, { Theme.Corner() })
	Theme.New("Frame", { Parent = safe, BackgroundTransparency = 1, Position = UDim2.fromOffset(6, 6), Size = UDim2.new(1, -12, 1, -12) }, { Theme.Corner(2), Theme.Stroke(2, Theme.SteelLight, true) })
	local dial, wheel = Sign.Dial({ Name = "Dial", Parent = safe, AnchorPoint = Vector2.new(0, 0.5) })
	local box = Theme.New("TextBox", {
		Name = "Box", Parent = safe, Text = "", PlaceholderText = "TYPE A CODE", ClearTextOnFocus = false, FontFace = Theme.Font, TextColor3 = Theme.Gold, PlaceholderColor3 = Theme.Muted,
		BackgroundColor3 = Theme.Ink, BorderSizePixel = 0, ClipsDescendants = true, AnchorPoint = Vector2.new(0, 1),
	}, { Theme.Corner() })
	local enter = Theme.Button({ Name = "Enter", Parent = safe, Text = "OPEN", AnchorPoint = Vector2.new(1, 1) })
	local answer = Theme.Text({ Name = "Answer", Parent = safe, TextYAlignment = Enum.TextYAlignment.Top })

	local friends = strip(frame, 2, "Friends", "INVITE FRIENDS", "INVITE")
	local lights = {}
	for i = 1, Config.Max do
		lights[i] = Theme.New("Frame", { Name = "Light" .. i, Parent = friends.Frame, BorderSizePixel = 0 }, { Theme.Corner(20), Theme.Stroke(2, Theme.Ink, true) })
	end
	local updates = strip(frame, 3, "Updates", "NEW LOOT ALERTS", "TELL ME")
	updates.Line.Text = "A Roblox notification when there is news"

	local waiting = -math.huge -- when the last code was sent, until it is answered
	local function send()
		if box.Text == "" or os.clock() - waiting < ANSWER_SECONDS then
			return
		end
		waiting = os.clock()
		Remotes.RedeemCode:FireServer(box.Text)
	end
	enter.Activated:Connect(send)
	box.FocusLost:Connect(function(pressedEnter)
		if pressedEnter then
			send()
		end
	end)
	Remotes.RedeemCode.OnClientEvent:Connect(function(paid, words)
		waiting = -math.huge
		answer.Text = words
		answer.TextColor3 = if paid then Theme.Green else Theme.Red
		if paid then
			box.Text = ""
		end
		-- A right code spins the dial round; a wrong one only rattles it
		wheel.Rotation = 0
		if paid then
			TweenService:Create(wheel, TweenInfo.new(0.9, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), { Rotation = 540 }):Play()
		else
			TweenService:Create(wheel, TweenInfo.new(0.07, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut, 2, true), { Rotation = 25 }):Play()
		end
	end)
	friends.Button.Activated:Connect(InviteController.Prompt)

	-- Right after the title, however wide the font makes it
	local function placeLights()
		local bulb, left = if small then 11 else 20, friends.Title.Position.X.Offset + friends.Title.TextBounds.X
		for i, light in lights do
			light.Size = UDim2.fromOffset(bulb, bulb)
			light.Position = UDim2.fromOffset(left + (if small then 9 else 16) + (i - 1) * (bulb + (if small then 5 else 9)), if small then 11 else 20)
		end
	end
	friends.Title:GetPropertyChangedSignal("TextBounds"):Connect(placeLights)

	-- Heights: the safe gets whatever the strips leave
	local function place()
		local tall = if small then 58 else 104
		local used = 0
		for _, row in { friends, updates } do
			if row.Frame.Visible then
				used += tall + GAP
			end
			local wide = if small then 96 else 170
			row.Frame.Size = UDim2.new(1, -2, 0, tall)
			row.Button.Size, row.Button.Position, row.Button.TextSize = UDim2.fromOffset(wide, if small then 36 else 56), UDim2.new(1, -10, 0.5, 0), if small then 19 else 32
			row.Title.Position, row.Title.Size, row.Title.TextSize = UDim2.fromOffset(12, if small then 5 else 10), UDim2.new(1, -wide - 34, 0, if small then 24 else 40), if small then 21 else 36
			row.Line.Position, row.Line.Size, row.Line.TextSize = UDim2.fromOffset(12, if small then 30 else 54), UDim2.new(1, -wide - 34, 0, if small then 26 else 44), if small then 11 else 18
		end
		placeLights()
		safe.Size = UDim2.new(1, -2, 1, -used)
		local side, left = if small then 64 else 150, if small then 92 else 206
		dial.Position, dial.Size = UDim2.new(0, if small then 16 else 30, 0.5, 0), UDim2.fromOffset(side, side)
		local button = if small then 84 else 150
		local height = if small then 38 else 68
		-- Box and answer sit around the middle, side by side with the dial
		box.Position, box.Size, box.TextSize = UDim2.new(0, left, 0.5, if small then 14 else 20), UDim2.new(1, -left - button - (if small then 24 else 42), 0, height), if small then 20 else 36
		enter.Position, enter.Size, enter.TextSize = UDim2.new(1, if small then -14 else -28, 0.5, if small then 14 else 20), UDim2.fromOffset(button, height), if small then 22 else 38
		answer.Position, answer.Size, answer.TextSize = UDim2.new(0, left, 0.5, if small then 18 else 30), UDim2.new(1, -left - 20, 0, if small then 18 else 30), if small then 14 else 24
	end

	function page.Layout(isSmall)
		small = isSmall
		place()
	end

	local function showFriends()
		local came = player:GetAttribute("Friends") or 0
		for i, light in lights do
			light.BackgroundColor3 = if i <= came then Theme.Gold else Theme.Off
		end
		friends.Line.Text = if came >= Config.Max then "All " .. Config.Max .. " rewards earned"
			else string.format("%d min of 2x cash for each new friend who stays %d min. They get $%d", Config.Boost, math.ceil(Config.StaySeconds / 60), Config.FriendCash)
	end
	player:GetAttributeChangedSignal("Friends"):Connect(showFriends)

	local asked = false
	function page.Refresh()
		showFriends()
		if asked or not frame.Visible then
			return
		end
		asked = true
		-- Roblox decides who may do either (age, already on, asked lately)
		task.spawn(function()
			friends.Frame.Visible = InviteController.Allowed()
			place()
		end)
		task.spawn(function()
			local ok, can = pcall(function()
				return ExperienceNotificationService:CanPromptOptInAsync()
			end)
			updates.Frame.Visible = (ok and can) or RunService:IsStudio()
			place()
		end)
	end
	updates.Button.Activated:Connect(function()
		local ok, problem = pcall(function()
			ExperienceNotificationService:PromptOptIn()
		end)
		if not ok then
			warn("[CodesPage] Could not open the alerts window:", problem)
			return
		end
		updates.Frame.Visible = false -- Roblox only asks once a month
		place()
	end)

	-- For gamepads
	function page.First()
		return box
	end

	page.Refresh()
	return page
end

return CodesPage
