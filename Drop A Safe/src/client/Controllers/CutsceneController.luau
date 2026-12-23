--[[
	The drop cutscene, only for whoever dropped the safe. The camera rides down beside it, watches
	the loot roll (Effects/LootRoll) in the wreck, then goes back to the player.

	DropController calls Expect() when a drop is going to smash. SmashController calls Land() when
	it does. Skipping, getting hit, dying or being robbed ends it at once; the loot is then shown
	straight away and RevealController tells the player what it was.
	The server keeps rivals off the loot while this plays (Config/Reveal), so it costs nothing to watch.
	While it runs, the local player has the attribute Cutscene.
]]
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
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
local HIDE = { "Drop", "Guide", "Shop", "Prompts" } -- screens that make no sense while watching
local UP = Vector3.new(0, 1, 0)
local EXPECT_SECONDS = 1.5 -- how long to wait for the server to throw the safe
local FALL_LIMIT = 8
local LOST_SECONDS = 1 -- safe gone but no smash: it bounced or got stuck

local expected -- { Until, Out, Old = safes already in the air }
local scene
local mapOnly = RaycastParams.new()
mapOnly.FilterType = Enum.RaycastFilterType.Include

local function controls(on)
	local ok, problem = pcall(function()
		local module = require(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule", 5))
		local list = module:GetControls()
		if on then
			list:Enable()
		else
			list:Disable()
		end
	end)
	if not ok then
		warn("[Cutscene] Could not switch the controls:", problem)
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
	ProximityPromptService.Enabled = true
	player:SetAttribute("Cutscene", nil)
	controls(true)
	done.Plate:Close()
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
		Home = camera.CFrame, View = camera.CFrame, Hidden = {},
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
		if not workspace:Raycast(from, direction * 15 + UP * 5, mapOnly) then
			return direction
		end
	end
	return wanted
end

-- Returns false when no cutscene is running, so the caller shows the loot some other way
function CutsceneController.Land(info, item)
	local mine = scene
	if not mine or mine.Info then
		return false
	end
	mine.Info, mine.Item = info, item
	local flat = (mine.View.Position - info.LootPosition) * Vector3.new(1, 0, 1)
	mine.Facing = clearSide(info.LootPosition, if flat.Magnitude > 1 then flat.Unit else mine.Out)
	local rank = Reveal.Rank(item.Rarity)
	local steps = 0
	mine.Roll = LootRoll.Play(item, info.LootPosition, info.RevealAt, function(rarity, event)
		if scene ~= mine then
			return
		end
		if event == "Step" then
			steps += 1
			mine.Plate:Step(rarity)
			Sounds.Cue("Tick", nil, 0.5, 0.9 + (steps % 3) * 0.12)
		elseif event == "Launch" then
			mine.Plate:Mystery()
			Sounds.Cue("Throw", nil, 0.5, 0.8)
			CameraFx.Shake(0.4)
		else
			mine.Shown = true
			mine.EndsAt = os.clock() + Reveal.Times(item.Rarity).Hold
			mine.Plate:Result(item, rarity, info.Luck)
			Sounds.Cue(item.Rarity, nil, 0.7)
			RevealController.Celebrate(mine.Plate.Board, rarity, rank)
			if rank >= Reveal.LaunchRank then
				Sounds.Cue("Metal", nil, 0.4, 0.8)
				CameraFx.Punch(1.5)
			end
		end
	end)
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

local function lootView(dt)
	local roll, position = scene.Roll, scene.Info.LootPosition
	local height = if roll.Over then 0 else math.max(roll.Height, 0)
	scene.Facing = CFrame.Angles(0, math.rad(9) * dt, 0) * scene.Facing
	local eye = position + scene.Facing * (13 + height * 0.3) + UP * (4.5 + height * 0.2)
	local target = position + UP * (1 + height)
	local goal = CFrame.lookAt(eye, target)
	scene.View = scene.View:Lerp(goal, 1 - math.exp(-(if height > 1 then 14 else 8) * dt))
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
		if scene.EndsAt and now > scene.EndsAt then
			return finish(false)
		end
		lootView(dt)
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
end

function CutsceneController.Start()
	mapOnly.FilterDescendantsInstances = { workspace:WaitForChild("Map") }
	workspace:WaitForChild("ActiveSafes")
	-- Before CameraFx, which adds its shake on top
	RunService:BindToRenderStep("DropASafeCutscene", Enum.RenderPriority.Camera.Value, step)
	Remotes.Bonked.OnClientEvent:Connect(function()
		finish(true)
	end)
	UserInputService.InputBegan:Connect(function(input)
		if scene and (input.KeyCode == Enum.KeyCode.Space or input.KeyCode == Enum.KeyCode.ButtonA) then
			finish(true)
		end
	end)
end

return CutsceneController
