--[[
	Sprinting and Zip Home: the keys, the touch buttons and the stamina meter.
	The server decides everything. We only ask, with Remotes.Sprint(true or false) and
	Remotes.UseAbility("Zip"), then draw the player attributes it sets.
]]
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)
local Stats = require(Shared.Util.Stats)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local ShopController = require(script.Parent.ShopController)

local SprintController = {}
local player = Players.LocalPlayer
local KEYS = { [Enum.KeyCode.LeftShift] = true, [Enum.KeyCode.Q] = true, [Enum.KeyCode.ButtonL2] = true }
local STILL_SECONDS = 0.15 -- turning around stops you for a frame or two, which is not letting go
local RETRY_SECONDS = 1 -- how long to wait for the server to start a sprint before asking again
local HIDE_SECONDS = 0.8 -- the meter stays this long after it is full
local LOW = 0.25 -- share of the meter where it turns red
local HINTS = 3 -- sprints before the key cap goes away
local WIDER = 5 -- degrees of extra view while sprinting

-- Shift is also Roblox's shift lock key, so that moves to Ctrl
local function moveShiftLock()
	local found = player:WaitForChild("PlayerScripts", 10)
	for _, name in { "PlayerModule", "CameraModule", "MouseLockController", "BoundKeys" } do
		found = found and found:WaitForChild(name, 10)
	end
	if found and found:IsA("StringValue") then
		found.Value = "LeftControl"
	end
end

-- Widens the view while sprinting. CameraFx remembers the normal view when a kick starts, so
-- ours comes off before its step each frame and goes back on top after it.
local function startView()
	local extra = 0
	local camera, plain -- the camera we widened and the view it had before
	RunService:BindToRenderStep("SprintViewOff", Enum.RenderPriority.Camera.Value - 1, function()
		if camera then
			camera.FieldOfView = plain
			camera = nil
		end
	end)
	RunService:BindToRenderStep("SprintViewOn", Enum.RenderPriority.Camera.Value + 2, function(dt)
		local goal = if player:GetAttribute("Sprinting") and not GuiService.ReducedMotionEnabled then WIDER else 0
		extra += (goal - extra) * math.min(dt * 7, 1)
		if goal == 0 and extra < 0.02 then
			extra = 0
			return
		end
		camera = workspace.CurrentCamera
		if camera then
			plain = camera.FieldOfView
			camera.FieldOfView = plain + extra
		end
	end)
end

local function isMoving()
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and not humanoid.PlatformStand and humanoid.MoveDirection.Magnitude > 0.1
end

function SprintController.Start()
	task.spawn(moveShiftLock)
	startView()
	local screen = Theme.Screen("Sprint", 1)

	-- Steel, like the cash plate
	local meter = Theme.New("Frame", { Name = "Stamina", Parent = screen, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0 }, { Theme.Corner(), Theme.Stroke(3, Theme.Ink, true) })
	local cap = Theme.KeyCap({ Parent = meter, AnchorPoint = Vector2.new(0, 0.5) })
	local track = Theme.New("Frame", { Name = "Track", Parent = meter, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Stroke(1.5, Theme.SteelLight, true) })
	local fill = Theme.New("Frame", { Name = "Fill", Parent = track, BackgroundColor3 = Theme.Green, BorderSizePixel = 0, Size = UDim2.fromScale(1, 1) })

	local sprint = Theme.Button({ Name = "SprintButton", Parent = screen, Visible = false, Text = "SPRINT", AnchorPoint = Vector2.new(1, 1) })
	Theme.Stroke(2, Theme.Ink, true).Parent = sprint
	local zip = Theme.Button({ Name = "ZipButton", Parent = screen, Visible = false, Text = "ZIP HOME", AnchorPoint = Vector2.new(1, 1) })
	Theme.Stroke(2, Theme.Ink, true).Parent = zip
	local zipKey = Theme.KeyCap({ Parent = zip, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 8, 0, 2), Rotation = 6 })

	local down = {} -- sprint keys held right now
	local toggled = false -- the touch button
	local want = false -- what we last told the server
	local askedAt = 0
	local spent = false -- ran dry; wait for a new press or some stamina
	local sprints = 0
	local wasSprinting = false
	local movedAt = 0
	local shownUntil = 0

	local function ask(on)
		if want ~= on then
			want, askedAt = on, os.clock()
			Remotes.Sprint:FireServer(on)
		end
	end
	local function setToggled(on)
		toggled = on
		sprint.BackgroundColor3 = if on then Theme.Gold else Theme.Steel
		sprint.TextColor3 = if on then Theme.Ink else Theme.White
	end
	local function letGo()
		table.clear(down)
		spent = false
		setToggled(false)
		ask(false)
	end
	setToggled(false)

	-- Low in the middle, or beside the DROP button while that is up
	local function placeMeter()
		local small = Layout.Small
		local hauling = player:GetAttribute("Carrying") == "Safe"
		if hauling then
			meter.AnchorPoint = Vector2.new(0, 1)
			meter.Position = if small then UDim2.new(0.5, 100, 1, -72) else UDim2.new(0.5, 160, 1, -120)
			meter.Size = if small then UDim2.fromOffset(80, 20) else UDim2.fromOffset(170, 32)
		else
			meter.AnchorPoint = Vector2.new(0.5, 1)
			meter.Position = UDim2.new(0.5, 0, 1, if small then -72 else -88)
			meter.Size = if small then UDim2.fromOffset(150, 20) else UDim2.fromOffset(250, 32)
		end
		local key = Layout.Key("SHIFT", "L2")
		-- On phones there is no room for the key beside DROP
		cap.Visible, cap.Text = key ~= nil and sprints <= HINTS and not (small and hauling), key or ""
		local width = if small then 38 else 56
		cap.Position, cap.Size, cap.TextSize = UDim2.new(0, 6, 0.5, 0), UDim2.fromOffset(width, if small then 12 else 20), if small then 11 else 17
		local inset = if small then 5 else 8
		local left = if cap.Visible then width + 14 else inset
		track.Position, track.Size = UDim2.fromOffset(left, inset), UDim2.new(1, -left - inset, 1, -inset * 2)
	end

	Layout.Bind(function()
		local small = Layout.Small
		sprint.Visible = Layout.Touch
		if toggled and not Layout.Touch then
			setToggled(false)
		end
		local key = Layout.Key("R", "UP")
		zipKey.Visible, zipKey.Text = key ~= nil, key or ""
		zipKey.Size, zipKey.TextSize = UDim2.fromOffset(if Layout.Gamepad then 32 else 26, if small then 20 else 26), if small then 14 else 18
		sprint.TextSize, zip.TextSize = if small then 18 else 26, if small then 16 else 24
		if small then
			-- Phones: stacked above the jump button
			sprint.Position, sprint.Size = UDim2.new(1, -16, 1, -100), UDim2.fromOffset(86, 38)
			zip.Position, zip.Size = UDim2.new(1, -16, 1, -146), UDim2.fromOffset(86, 36)
		elseif Layout.Touch then
			-- Tablets: Sprint above the jump button, Zip beside it, both under the Lucky Minute ticket
			sprint.Position, sprint.Size = UDim2.new(1, -50, 1, -220), UDim2.fromOffset(120, 50)
			zip.Position, zip.Size = UDim2.new(1, -180, 1, -220), UDim2.fromOffset(120, 50)
		else
			-- Just above the Lucky Minute ticket
			zip.Position, zip.Size = UDim2.new(1, -18, 1, -68), UDim2.fromOffset(150, 44)
		end
		placeMeter()
	end)
	player:GetAttributeChangedSignal("Carrying"):Connect(placeMeter)

	-- Zip Home
	local zippedAt = 0
	local function zipWait()
		return math.max((player:GetAttribute("ZipReadyAt") or 0) - workspace:GetServerTimeNow(), 0)
	end
	local function canZip()
		return player:GetAttribute("Zip") == 1 and zipWait() <= 0 and player:GetAttribute("Carrying") ~= "Safe" and not player:GetAttribute("CarryStolen")
	end
	local function drawZip()
		zip.Visible = player:GetAttribute("Zip") == 1
		if not zip.Visible then
			return
		end
		local left, can = zipWait(), canZip()
		zip.Text = if left > 0 then math.ceil(left) .. "s" else "ZIP HOME"
		zip.BackgroundColor3 = if can then Upgrades.Zip.Color else Theme.Off
		zip.TextColor3 = if can then Theme.Ink else Theme.Muted
		zip.AutoButtonColor = can
	end
	local function useZip()
		if canZip() and os.clock() - zippedAt > 0.5 then
			zippedAt = os.clock()
			Remotes.UseAbility:FireServer("Zip")
		end
	end
	zip.Activated:Connect(useZip)
	for _, name in { "Zip", "ZipReadyAt", "Carrying", "CarryStolen" } do
		player:GetAttributeChangedSignal(name):Connect(drawZip)
	end

	sprint.Activated:Connect(function()
		spent = false
		setToggled(not toggled)
	end)
	UserInputService.InputBegan:Connect(function(input, handled)
		if handled then
			return
		end
		if KEYS[input.KeyCode] then
			down[input.KeyCode] = true
			spent = false
		elseif input.KeyCode == Enum.KeyCode.R or (input.KeyCode == Enum.KeyCode.DPadUp and not ShopController.IsOpen()) then
			useZip()
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		down[input.KeyCode] = nil
	end)
	-- Keys let go while the window or a text box has the focus are never reported
	UserInputService.WindowFocusReleased:Connect(letGo)
	UserInputService.TextBoxFocused:Connect(letGo)
	player.CharacterAdded:Connect(letGo)
	player.CharacterRemoving:Connect(letGo)

	RunService.RenderStepped:Connect(function()
		local trying = toggled or next(down) ~= nil
		local sprinting = player:GetAttribute("Sprinting") == true
		if not (trying or want or sprinting or meter.Visible) then
			wasSprinting = false
			return
		end
		local now = os.clock()
		local full = Stats.StaminaSeconds(player)
		local left = Stats.StaminaNow(player, workspace:GetServerTimeNow())

		if sprinting and not wasSprinting then
			sprints += 1
			if sprints == HINTS + 1 then
				placeMeter()
			end
		elseif want and not sprinting then
			if wasSprinting and left < Game.StaminaNeeded then
				spent = true -- the server stopped us
				ask(false)
			elseif now - askedAt > RETRY_SECONDS then
				ask(false) -- it never started, so ask again below
			end
		end
		wasSprinting = sprinting
		if spent and left >= full / 3 then
			spent = false
		end

		if isMoving() then
			movedAt = now
		end
		-- A little over what the server needs, because our clocks differ slightly
		ask(trying and not spent and now - movedAt < STILL_SECONDS and (want or left >= Game.StaminaNeeded + 0.1))

		-- Up from the start until the first sprint, so new players see the key
		if sprinting or left < full - 0.01 or sprints == 0 then
			shownUntil = now + HIDE_SECONDS
		end
		meter.Visible = now < shownUntil
		if meter.Visible then
			local share = left / full
			fill.Size = UDim2.fromScale(share, 1)
			fill.BackgroundColor3 = if share < LOW then Theme.Red else Theme.Green
		end
	end)

	-- Death stops the sprint at once, instead of when the body goes
	local function watch(character)
		local humanoid = character:WaitForChild("Humanoid", 10)
		if humanoid then
			humanoid.Died:Connect(letGo)
		end
	end
	player.CharacterAdded:Connect(watch)
	if player.Character then
		task.spawn(watch, player.Character)
	end

	-- The countdown
	while true do
		drawZip()
		task.wait(0.25)
	end
end

return SprintController
