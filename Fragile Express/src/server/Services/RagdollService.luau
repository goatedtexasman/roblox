--[[
	RagdollService
	Self-launch: turns a character into a ragdoll, flings it, and stands it back
	up after 2 seconds of being still. Players never take damage from this.

	How it works
	  Server: swaps every Motor6D for a BallSocketConstraint (motors disabled,
	  not destroyed, so recovery is instant), makes limbs collide, and fires
	  RagdollStart to the owning client.
	  Client (RagdollClient): characters are client-owned, so the client puts the
	  Humanoid in the Physics state, moves to the muzzle and applies the launch
	  velocity. That avoids the rubber-banding you get setting it from the server.
	  Recovery: server re-enables motors, fires RagdollEnd; client stands up.

	Player attribute: Ragdolled (boolean)
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local PackageService = require(script.Parent.PackageService)

local RagdollService = {}

type RagdollState = {
	Started: number,
	StillTime: number,
	Created: { Instance },
	Motors: { Motor6D },
	Collide: { [BasePart]: boolean },
}

local states: { [Player]: RagdollState } = {}

function RagdollService.IsRagdolled(player: Player): boolean
	return states[player] ~= nil
end

local function prepareCharacter(character: Model)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		-- Keep joints when "dying" mid-ragdoll and don't kill on neck stretch.
		humanoid.BreakJointsOnDeath = false
		humanoid.RequiresNeck = false
	end
end

local function makeRagdoll(character: Model): RagdollState
	local state: RagdollState = {
		Started = os.clock(),
		StillTime = 0,
		Created = {},
		Motors = {},
		Collide = {},
	}
	for _, motor in character:GetDescendants() do
		if motor:IsA("Motor6D") and motor.Part0 and motor.Part1 and motor.Name ~= "RootJoint" and motor.Name ~= "Root" then
			local a0 = Instance.new("Attachment")
			a0.Name = "RagdollA0"
			a0.CFrame = motor.C0
			a0.Parent = motor.Part0
			local a1 = Instance.new("Attachment")
			a1.Name = "RagdollA1"
			a1.CFrame = motor.C1
			a1.Parent = motor.Part1
			local socket = Instance.new("BallSocketConstraint")
			socket.Attachment0 = a0
			socket.Attachment1 = a1
			socket.LimitsEnabled = true
			socket.TwistLimitsEnabled = true
			socket.UpperAngle = 60 -- GUESS: loose but not spaghetti
			socket.TwistLowerAngle = -45
			socket.TwistUpperAngle = 45
			socket.Parent = motor.Parent
			table.insert(state.Created, a0)
			table.insert(state.Created, a1)
			table.insert(state.Created, socket)
			motor.Enabled = false
			table.insert(state.Motors, motor)
		end
	end
	for _, part in character:GetDescendants() do
		if part:IsA("BasePart") and part.Name ~= "HumanoidRootPart" and not part:FindFirstAncestorWhichIsA("Accessory") then
			if part:GetAttribute("PackageId") == nil then
				state.Collide[part] = part.CanCollide
				part.CanCollide = true
			end
		end
	end
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		state.Collide[root] = root.CanCollide
		root.CanCollide = false
	end
	return state
end

local function restore(player: Player, state: RagdollState)
	for _, motor in state.Motors do
		if motor.Parent then
			motor.Enabled = true
		end
	end
	for _, inst in state.Created do
		inst:Destroy()
	end
	for part, collide in state.Collide do
		if part.Parent then
			part.CanCollide = collide
		end
	end
end

function RagdollService.Recover(player: Player)
	local state = states[player]
	if not state then
		return
	end
	states[player] = nil
	restore(player, state)
	player:SetAttribute("Ragdolled", false)
	if player.Parent then
		Remotes.Get("RagdollEnd"):FireClient(player)
	end
	-- Courier: put down any package they were carrying, then settle checks run.
	PackageService.DropCarried(player)
end

-- Returns false if the player can't be launched right now.
function RagdollService.Launch(player: Player, muzzle: CFrame, velocity: Vector3): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not (character and humanoid and root) or humanoid.Health <= 0 or states[player] then
		return false
	end
	prepareCharacter(character)
	root.Anchored = false
	states[player] = makeRagdoll(character)
	player:SetAttribute("Ragdolled", true)
	-- Server-side move too, so other clients see the start point right away.
	character:PivotTo(muzzle)
	Remotes.Get("RagdollStart"):FireClient(player, muzzle, velocity)
	return true
end

function RagdollService.Init()
	Players.PlayerAdded:Connect(function(player)
		player:SetAttribute("Ragdolled", false)
		player.CharacterAdded:Connect(function(character)
			-- New character after a reset: old constraints went with the old one.
			if states[player] then
				states[player] = nil
				player:SetAttribute("Ragdolled", false)
				PackageService.DropCarried(player)
			end
			prepareCharacter(character)
		end)
	end)
	Players.PlayerRemoving:Connect(function(player)
		states[player] = nil
	end)

	RunService.Heartbeat:Connect(function(dt)
		for player, state in states do
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not root then
				continue
			end
			local age = os.clock() - state.Started
			if age > 0.4 and root.AssemblyLinearVelocity.Magnitude < Config.Ragdoll.StillSpeed then
				state.StillTime += dt
			else
				state.StillTime = 0
			end
			if state.StillTime >= Config.Ragdoll.RecoverStillTime or age > Config.Ragdoll.MaxTime then
				RagdollService.Recover(player)
			end
		end
	end)
end

return RagdollService
