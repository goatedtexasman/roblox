--[[
	Draws the pet hopping beside every player who has one out. Only looks: each client moves the
	pets it can see, nothing collides, and the server knows only the Pet attribute.
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Models = require(game:GetService("ReplicatedStorage").Shared.Util.Models)

local PetController = {}
local FAR = 220 -- studs from the camera; further pets are hidden
local SPOT = Vector3.new(3.4, 0, 2.6) -- beside and a little behind, clear of the safe overhead
local HOP = 1.1 -- studs high at full speed
local HOPS = 0.16 -- hops per stud travelled
local MAX_RATE = 3.6 -- hops per second, however fast the owner is
local SNAP = 45 -- studs behind before it jumps to its owner

local pets = {} -- [player] = { Id, Model, Position, Yaw, Phase, Speed }

local function remove(player)
	if pets[player] then
		pets[player].Model:Destroy()
		pets[player] = nil
	end
end

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.RespectCanCollide = true

-- The floor under the pet's spot. While its owner is in the air, or beyond an edge, it stays level
-- with their feet.
local function floorAt(spot, feet)
	local hit = workspace:Raycast(Vector3.new(spot.X, feet + 3, spot.Z), Vector3.new(0, -7, 0), params)
	return if hit then hit.Position.Y else feet
end

local function step(player, dt)
	local id = player:GetAttribute("Pet")
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not id or not root or not humanoid or humanoid.Health <= 0 then
		remove(player)
		return
	end
	local pet = pets[player]
	if pet and pet.Id ~= id then
		remove(player)
		pet = nil
	end
	local camera = workspace.CurrentCamera
	if (camera.CFrame.Position - root.Position).Magnitude > FAR then
		if pet then
			pet.Model.Parent = nil
			pet.Hidden = true
		end
		return
	end

	local feet = root.Position.Y - root.Size.Y / 2 - humanoid.HipHeight
	local _, facing = root.CFrame:ToOrientation()
	local spot = root.Position + CFrame.Angles(0, facing, 0):VectorToWorldSpace(SPOT)
	local goal = Vector3.new(spot.X, floorAt(spot, feet), spot.Z)
	if not pet then
		pet = { Id = id, Model = Models.Pet(id), Position = goal, Yaw = facing, Phase = 0, Speed = 0, Hidden = true }
		pets[player] = pet
	end
	if pet.Hidden or (goal - pet.Position).Magnitude > SNAP then
		pet.Position, pet.Hidden = goal, false
		pet.Model.Parent = workspace
	end

	-- The same at any frame rate
	local before = pet.Position
	pet.Position = before:Lerp(goal, 1 - math.exp(-7 * dt))
	local moved = (pet.Position - before) * Vector3.new(1, 0, 1)
	pet.Speed += (moved.Magnitude / math.max(dt, 1e-3) - pet.Speed) * (1 - math.exp(-10 * dt))
	local running = math.clamp(pet.Speed / 14, 0, 1)

	-- Looks where it is going, and where its owner looks once it stops
	local yaw = if running > 0.15 then math.atan2(-moved.X, -moved.Z) else facing
	local turn = (yaw - pet.Yaw + math.pi) % (2 * math.pi) - math.pi
	pet.Yaw += turn * (1 - math.exp(-9 * dt))

	pet.Phase += math.min(pet.Speed * HOPS, MAX_RATE) * dt
	local wave = pet.Phase * math.pi
	local hop = math.abs(math.sin(wave)) * HOP * running
	local pitch = math.cos(wave) * (if math.sin(wave) >= 0 then 1 else -1) * 0.22 * running -- nose up, then down
	local breath = math.sin(os.clock() * 2.4) * 0.03 * (1 - running) -- rocks a little while it waits
	pet.Model:PivotTo(CFrame.new(pet.Position + Vector3.new(0, hop, 0)) * CFrame.Angles(0, pet.Yaw, 0) * CFrame.Angles(pitch, 0, breath))
end

function PetController.Start()
	params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }
	Players.PlayerRemoving:Connect(remove)
	RunService.RenderStepped:Connect(function(dt)
		for _, player in Players:GetPlayers() do
			step(player, dt)
		end
	end)
end

return PetController
