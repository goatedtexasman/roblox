--[[
	The drop cutscene, only for whoever dropped the safe. The camera rides down beside it, watches
	the opening (Effects/LootRoll) in the wreck, then goes back to the player.

	DropController calls Expect() when a drop is going to smash. SmashController calls Land() when
	it does. Skipping, getting hit, dying or being robbed ends it at once; the loot is then shown
	straight away and RevealController tells the player what it was.
	Nobody else can take the loot (LootService), so it costs nothing to watch.
	While it runs, the local player has the attribute Cutscene.
]]
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Remotes = require(Shared.Remotes)
local Reveal = require(Shared.Config.Reveal)
local RollPlate = require(script.Parent.Parent.UI.RollPlate)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local LootRoll = require(script.Parent.Parent.Effects.LootRoll)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local AlertController = require(script.Parent.AlertController)
local LootController = require(script.Parent.LootController)
local RevealController = require(script.Parent.RevealController)

local CutsceneController = {}
local player = Players.LocalPlayer
local HIDE = { "Hud", "Drop", "Guide", "Shop", "Sprint", "Prompts", "Invite" } -- screens that make no sense while watching
local HIDE_CORE = { Enum.CoreGuiType.PlayerList, Enum.CoreGuiType.Chat, Enum.CoreGuiType.Backpack } -- Roblox's own, which would sit on the film bars
local UP = Vector3.new(0, 1, 0)
local EXPECT_SECONDS = 1.5 -- how long to wait for the server to throw the safe
local FALL_LIMIT = 8
local LOST_SECONDS = 1 -- safe gone but no smash: it bounced or got stuck

local expected -- { Until, Out, Old = safes already in the air }
local scene
local flash
local mapOnly = RaycastParams.new()
mapOnly.FilterType = Enum.RaycastFilterType.Include

-- Walking around blind could take the player off the edge
local function controls(on)
	local ok, problem = pcall(function()
		require("@rbx/PlayerModule").ControlModule.Enabled = on
	end)
	if not ok then
		warn("[Cutscene] Could not switch the controls:", problem)
	end
end

-- Over the whole picture: a flash, darkness, or strong colours. Without seconds it is there at once.
local function grade(brightness, saturation, contrast, seconds)
	if seconds then
		TweenService:Create(flash, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Brightness = brightness, Saturation = saturation, Contrast = contrast }):Play()
	else
		flash.Brightness, flash.Saturation, flash.Contrast = brightness, saturation, contrast
	end
end

local function finish(early)
	local done = scene
	if not done then
		return
	end
	scene = nil
	local camera = workspace.CurrentCamera
	camera.CFrame = done.Home -- the camera script carries on from here, facing the same way as before
	camera.CameraType = Enum.CameraType.Custom
	for _, gui in done.Hidden do
		gui.Enabled = true
	end
	for _, kind in done.HiddenCore do
		StarterGui:SetCoreGuiEnabled(kind, true)
	end
	grade(0, 0, 0, 0.1)
	ProximityPromptService.Enabled = true
	done.Plate:Close()
	player:SetAttribute("Cutscene", nil)
	controls(true)
	if done.Roll then
		done.Roll:Cancel()
	end
	if early and done.Info and not done.Shown then
		LootController.Unveil(done.Info.RevealAt)
		RevealController.Show(done.Item, done.Info.Luck)
	end
end

local function begin(safe, out)
	finish(true)
	local camera = workspace.CurrentCamera
	scene = {
		Safe = safe, Root = safe.PrimaryPart, Out = out, Side = UP:Cross(out), StartedAt = os.clock(),
		Home = camera.CFrame, View = camera.CFrame, Hidden = {}, HiddenCore = {},
		Plate = RollPlate.New(function()
			finish(true)
		end),
	}
	camera.CameraType = Enum.CameraType.Scriptable
	player:SetAttribute("Cutscene", true)
	for _, name in HIDE do
		local gui = player.PlayerGui:FindFirstChild(name)
		if gui and gui.Enabled then
			gui.Enabled = false
			table.insert(scene.Hidden, gui)
		end
	end
	for _, kind in HIDE_CORE do
		if StarterGui:GetCoreGuiEnabled(kind) then
			StarterGui:SetCoreGuiEnabled(kind, false)
			table.insert(scene.HiddenCore, kind)
		end
	end
	ProximityPromptService.Enabled = false
	controls(false)
end

-- The safe about to be thrown is going to smash. out is the way it is thrown, flat.
function CutsceneController.Expect(out)
	local old = {}
	for _, safe in workspace.ActiveSafes:GetChildren() do
		old[safe] = true
	end
	expected = { Until = os.clock() + EXPECT_SECONDS, Out = out, Old = old }
end

local function findSafe()
	for _, safe in workspace.ActiveSafes:GetChildren() do
		if not expected.Old[safe] and safe:GetAttribute("Falling") and safe:GetAttribute("DroppedBy") == player.UserId and safe.PrimaryPart then
			return safe
		end
	end
	return nil
end

-- The direction from the loot with a clear view of it, as close as possible to the one we have
local function clearSide(position, wanted)
	local from = position + UP * 1.5
	for _, turn in { 0, 40, -40, 80, -80, 125, -125, 180 } do
		local direction = CFrame.Angles(0, math.rad(turn), 0) * wanted
		if not workspace:Raycast(from, direction * 20 + UP * 4, mapOnly) then
			return direction
		end
	end
	return wanted
end

-- Sounds and camera kicks for each moment of the opening. Everything here is quiet on purpose.
local function onEvent(mine, event, rarity)
	local item, plate = mine.Item, mine.Plate
	local rank = Reveal.Rank(rarity.Id)
	if event == "Step" then
		plate:Step(rarity)
		Sounds.Cue("Tick", nil, 0.7, 0.8 + rank * 0.12)
		if rank > 1 then
			Sounds.Cue("Metal", nil, 0.2, 0.9 + rank * 0.08)
			CameraFx.Punch(0.3 + rank * 0.12)
			CameraFx.Fov(-2 - rank) -- a jump closer
		end
	elseif event == "Launch" then
		plate:Mystery()
		Sounds.Cue("Throw", nil, 0.5, 0.8)
		CameraFx.Shake(0.4)
	elseif event == "Open" then
		plate:Mystery()
		if not GuiService.ReducedMotionEnabled then
			grade(0.3, 0, 0)
		end
		grade(-0.3, -0.25, 0, 0.25) -- the world goes dark around the glowing shapes
		Sounds.Cue("Rubble", nil, 0.5, 1.1)
		CameraFx.Shake(0.25 + rank * 0.08)
		CameraFx.Fov(4 + rank)
	elseif event == "Done" then
		mine.ShownAt = os.clock()
		plate:Duck()
		mine.EndsAt = os.clock() + Reveal.Times(item.Rarity).Hold
		grade(-0.1, 0.3, 0.3) -- its colours pop, and daylight only comes back when it lands
		Sounds.Cue(item.Rarity, nil, 0.7)
		CameraFx.Fov(-6 - rank)
	elseif event == "Slam" then
		grade(0, 0, 0, 0.8)
		mine.Shown = true
		plate:Result(item, rarity, mine.Info.Luck)
		Sounds.Cue("Metal", nil, 0.5, 0.8)
		Sounds.Cue("Rubble", nil, 0.5)
		CameraFx.Punch(0.8 + rank * 0.15)
		CameraFx.Shake(0.3 + rank * 0.07)
		RevealController.Celebrate(plate.Board, rarity, rank, true)
	end
end

-- Returns false when no cutscene is running, so the caller shows the loot some other way
function CutsceneController.Land(info, item, tier)
	local mine = scene
	if not mine or mine.Info then
		return false
	end
	mine.Info, mine.Item = info, item
	-- The opening moves this when it is done. Set now, so a failure in there can't trap the player here.
	mine.EndsAt = os.clock() + math.max(info.RevealAt - workspace:GetServerTimeNow(), 0) + Reveal.Times(item.Rarity).Hold + 1
	local flat = (mine.View.Position - info.LootPosition) * Vector3.new(1, 0, 1)
	mine.Facing = clearSide(info.LootPosition, if flat.Magnitude > 1 then flat.Unit else mine.Out)
	mine.Roll = LootRoll.Play({
		Item = item, Tier = tier, Position = info.LootPosition, RevealAt = info.RevealAt, Facing = mine.Facing, Star = true,
		OnEvent = function(event, rarity)
			if scene == mine then
				onEvent(mine, event, rarity)
			end
		end,
	})
	return true
end

local function fallView(now)
	local root = scene.Root
	if root.Parent then
		scene.Focus = root.Position
		local speed = root.AssemblyLinearVelocity.Magnitude
		CameraFx.Fov(math.min(speed / 25, 11)) -- the faster it goes, the wider the view
	elseif not scene.Focus then
		return
	end
	local eye = scene.Focus + scene.Out * 15 + scene.Side * 8 + UP * 9
	-- Never inside a wall
	local hit = workspace:Raycast(scene.Focus, eye - scene.Focus, mapOnly)
	if hit then
		eye = scene.Focus + (hit.Position - scene.Focus) * 0.85
	end
	local goal = CFrame.lookAt(eye, scene.Focus - UP * 2)
	local blend = math.clamp((now - scene.StartedAt) / 0.4, 0, 1)
	scene.View = if blend < 1 then scene.Home:Lerp(goal, 1 - (1 - blend) ^ 3) else goal
end

-- Low and close, so the safe towers over you as it grows
local function lootView(dt)
	local roll = scene.Roll
	local height = math.max(roll.Height, 0)
	scene.Facing = CFrame.Angles(0, math.rad(7) * dt, 0) * scene.Facing
	local ground = scene.Info.LootPosition
	local back = 8 + roll.Size * 5.8 + height * 0.3
	local shown = if scene.ShownAt then os.clock() - scene.ShownAt else 0
	back += (8.3 - math.min(shown * 0.35, 1) - back) * roll.Close -- creeping closer while you look
	local eye = ground + scene.Facing * back + UP * (1.6 + roll.Size * (1 - roll.Close) + height * 0.2)
	local from = ground + UP * 1.5
	local hit = workspace:Raycast(from, eye - from, mapOnly)
	if hit then
		eye = from + (hit.Position - from) * 0.85
	end
	local goal = CFrame.lookAt(eye, roll.Focus - UP * 0.6) -- a bit low, so the sign doesn't cover it
	scene.View = scene.View:Lerp(goal, 1 - math.exp(-(if height > 1 then 14 else 9) * dt))
end

local function step(dt)
	local now = os.clock()
	if expected then
		local safe = findSafe()
		if safe then
			local out = expected.Out
			expected = nil
			begin(safe, out)
		elseif now > expected.Until then
			expected = nil
		end
	end
	if not scene then
		return
	end
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or AlertController.ThiefRoot() then
		return finish(true)
	end
	if scene.Info then
		if now > scene.EndsAt then
			return finish(true)
		end
		if scene.Roll then
			lootView(dt)
		end
	else
		if not scene.Root.Parent or scene.Safe.Parent ~= workspace.ActiveSafes then
			scene.LostAt = scene.LostAt or now
		end
		if now - scene.StartedAt > FALL_LIMIT or (scene.LostAt and now - scene.LostAt > LOST_SECONDS) then
			return finish(true)
		end
		fallView(now)
	end
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable -- a respawn or another script may have reset it
	camera.CFrame = scene.View
	camera.Focus = CFrame.new(if scene.Roll then scene.Roll.Focus else scene.Focus or scene.View.Position) -- Roblox lights what is near it best
end

local function typing()
	local bar = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	return UserInputService:GetFocusedTextBox() ~= nil or (bar ~= nil and bar.IsFocused)
end

function CutsceneController.Start()
	mapOnly.FilterDescendantsInstances = { workspace:WaitForChild("Map") }
	workspace:WaitForChild("ActiveSafes")
	flash = Instance.new("ColorCorrectionEffect")
	flash.Name = "CutsceneFlash"
	flash.Parent = Lighting
	-- Before CameraFx, which adds its shake on top
	RunService:BindToRenderStep("DropASafeCutscene", Enum.RenderPriority.Camera.Value, step)
	Remotes.Bonked.OnClientEvent:Connect(function()
		finish(true)
	end)
	UserInputService.InputBegan:Connect(function(input)
		if scene and ((input.KeyCode == Enum.KeyCode.Space and not typing()) or input.KeyCode == Enum.KeyCode.ButtonA) then
			finish(true)
		end
	end)
end

return CutsceneController
