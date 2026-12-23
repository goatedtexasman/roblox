--[[
	Body movement made in code, for every player this client can see: arms up while carrying, a
	heave when a safe is dropped, and the Frying Pan swing.
	There are no uploaded animations. Each frame, after Roblox has played its own walk and idle,
	we turn the arm and waist joints towards our pose. Angles are degrees: X swings an arm
	forward and up (180 is straight up), Z moves it sideways.
	The server only helps with one thing: PanService counts swings in the tool's Swings attribute.
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Game = require(game:GetService("ReplicatedStorage").Shared.Config.Game)

local AnimationController = {}
local localPlayer = Players.LocalPlayer
local FAR = 250 -- studs from the camera; nobody can see an arm move further away than this
local BLEND = 12 -- how fast arms go up and come down, higher is quicker

local function angles(x, y, z)
	return CFrame.Angles(math.rad(x), math.rad(y), math.rad(z))
end

local PARTS = {
	RightShoulder = "RightUpperArm", LeftShoulder = "LeftUpperArm",
	RightElbow = "RightLowerArm", LeftElbow = "LeftLowerArm", Waist = "UpperTorso",
}

-- Hands flat under whatever is over the head. A safe is wider than loot.
-- The waist stays straight, or Roblox's idle moves lean the hands away from the load.
local CARRY = {
	Safe = { RightShoulder = angles(174, 0, 8), LeftShoulder = angles(174, 0, -8), RightElbow = angles(6, 0, 0), LeftElbow = angles(6, 0, 0), Waist = CFrame.identity },
	Loot = { RightShoulder = angles(172, 0, -5), LeftShoulder = angles(172, 0, 5), RightElbow = angles(8, 0, 0), LeftElbow = angles(8, 0, 0), Waist = CFrame.identity },
}

-- One-off moves: { seconds, pose } steps. The first step starts from wherever the body is and
-- the last one fades back out.
local HEAVE = {
	{ 0.09, { RightShoulder = angles(195, 0, 8), LeftShoulder = angles(195, 0, -8), RightElbow = angles(35, 0, 0), LeftElbow = angles(35, 0, 0), Waist = angles(14, 0, 0) } },
	{ 0.12, { RightShoulder = angles(75, 0, 4), LeftShoulder = angles(75, 0, -4), RightElbow = angles(0, 0, 0), LeftElbow = angles(0, 0, 0), Waist = angles(-28, 0, 0) } },
	{ 0.16, { RightShoulder = angles(60, 0, 4), LeftShoulder = angles(60, 0, -4), RightElbow = angles(8, 0, 0), LeftElbow = angles(8, 0, 0), Waist = angles(-20, 0, 0) } },
	{ 0.22 },
}
local SWING = {
	{ 0.08, { RightShoulder = angles(165, 0, 25), RightElbow = angles(50, 0, 0), Waist = angles(6, -28, 0) } },
	{ 0.1, { RightShoulder = angles(55, 0, -30), RightElbow = angles(0, 0, 0), Waist = angles(-14, 32, 0) } },
	{ 0.1, { RightShoulder = angles(40, 0, -38), RightElbow = angles(5, 0, 0), Waist = angles(-12, 36, 0) } },
	{ 0.2 },
}

local rigs = {} -- [player] = { Character, Joints, Up, Kind, Move, MoveAt, From }

-- Joints are Motor6Ds, or AnimationConstraints on places with Roblox's newer avatar joints.
-- Both are turned through Transform. nil for old six-part bodies, which keep Roblox's own moves.
local function findJoints(character)
	local joints = {}
	for name, partName in PARTS do
		local part = character:FindFirstChild(partName)
		local joint = part and part:FindFirstChild(name)
		if not joint or not (joint:IsA("Motor6D") or joint:IsA("AnimationConstraint")) then
			return nil
		end
		joints[name] = joint
	end
	return joints
end

local function rigOf(player)
	local character = player.Character
	local rig = rigs[player]
	if rig and rig.Character == character and (rig.Joints or os.clock() < rig.LookAgainAt) then
		return rig
	end
	if not character then
		rigs[player] = nil
		return nil
	end
	rig = { Character = character, Joints = findJoints(character), Up = 0, LookAgainAt = os.clock() + 1 }
	rigs[player] = rig
	return rig
end

local function play(player, move)
	local rig = rigOf(player)
	if rig and rig.Joints then
		rig.From = {}
		for name, joint in rig.Joints do
			rig.From[name] = joint.Transform
		end
		rig.Move, rig.MoveAt = move, os.clock()
	end
end

-- Turns the joints for the move being played. Returns false once it is over.
local function applyMove(rig, now)
	local left = now - rig.MoveAt
	local from = rig.From
	for _, step in rig.Move do
		local seconds, pose = step[1], step[2]
		if left < seconds then
			local share = TweenService:GetValue(left / seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
			for name, joint in rig.Joints do
				local start = from[name]
				local goal = if pose then pose[name] else nil
				if start and (goal or not pose) then
					joint.Transform = start:Lerp(goal or joint.Transform, share)
				end
			end
			return true
		end
		left -= seconds
		from = pose or from
	end
	return false
end

local function update(player, dt, now, eye)
	local rig = rigOf(player)
	if not rig or not rig.Joints then
		return
	end
	local kind = player:GetAttribute("Carrying")
	if CARRY[kind] then
		rig.Kind = kind
	end
	rig.Up += ((if CARRY[kind] then 1 else 0) - rig.Up) * math.min(dt * BLEND, 1)
	if rig.Up < 0.01 and not rig.Move then
		return
	end
	local root = rig.Character.PrimaryPart
	if not root or (root.Position - eye).Magnitude > FAR then
		rig.Move = nil
		return
	end
	if rig.Move then
		if applyMove(rig, now) then
			rig.Up = if CARRY[kind] then rig.Up else 0 -- the heave already brings the arms down
			return
		end
		rig.Move = nil
	end
	if rig.Up >= 0.01 then
		for name, goal in CARRY[rig.Kind] do
			rig.Joints[name].Transform = rig.Joints[name].Transform:Lerp(goal, rig.Up)
		end
	end
end

local function watchPan(player, tool)
	if tool.Name ~= "Frying Pan" or not tool:IsA("Tool") then
		return
	end
	if player ~= localPlayer then
		tool:GetAttributeChangedSignal("Swings"):Connect(function()
			play(player, SWING)
		end)
		return
	end
	-- Your own swing starts on the click instead of waiting for the server
	local ready = 0
	tool.Activated:Connect(function()
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if os.clock() >= ready and humanoid and humanoid.Health > 0 and not humanoid.PlatformStand and not player:GetAttribute("Carrying") then
			ready = os.clock() + Game.PanCooldown
			play(player, SWING)
		end
	end)
end

local function watchPlayer(player)
	-- The pan moves between the backpack and the hand, so remember which ones are connected
	local seen = setmetatable({}, { __mode = "k" })
	local function look(child)
		if child:IsA("Tool") and not seen[child] then
			seen[child] = true
			watchPan(player, child)
		end
	end
	local function onCharacter(character)
		character.ChildAdded:Connect(look)
		for _, child in character:GetChildren() do
			look(child)
		end
	end
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		onCharacter(player.Character)
	end
end

function AnimationController.Start()
	Players.PlayerAdded:Connect(watchPlayer)
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		rigs[player] = nil
	end)

	-- Only a thrown safe is Falling. One knocked out of your hands is not, so it gets no heave.
	workspace:WaitForChild("ActiveSafes").ChildAdded:Connect(function(safe)
		local owner = safe:GetAttribute("Falling") and Players:GetPlayerByUserId(safe:GetAttribute("DroppedBy") or 0)
		if owner then
			play(owner, HEAVE)
		end
	end)

	-- PreSimulation comes after Roblox's animations have moved the joints for this frame
	RunService.PreSimulation:Connect(function(dt)
		local now, eye = os.clock(), workspace.CurrentCamera.CFrame.Position
		for _, player in Players:GetPlayers() do
			update(player, dt, now, eye)
		end
	end)
end

return AnimationController
