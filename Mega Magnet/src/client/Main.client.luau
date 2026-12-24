-- Flies your helicopter, tells the server what the magnet touches, and draws everyone else
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Items = require(ReplicatedStorage.Shared.Items)
local Haul = require(ReplicatedStorage.Shared.Haul)
local Swing = require(ReplicatedStorage.Shared.Swing)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Stats = require(ReplicatedStorage.Shared.Stats)
local Helis = require(ReplicatedStorage.Shared.Helis)
local Rig = require(script.Parent.Rig)
local Hud = require(script.Parent.Hud)
local Talk = require(script.Parent.Talk)

local me = Players.LocalPlayer
local map = workspace:WaitForChild("Map")
local items = map:WaitForChild("Items")
local buildings = map:WaitForChild("Buildings")

local rig = Rig.new()
local walking = true
local haul = {}
local radius = Haul.radius(Items, haul)
local state, home
local others = {} -- [userId] = { rig, heli, magnet, toHeli, toMagnet }

-- Where a helicopter sits while its pilot is on foot
local function parked(yard)
	local heli = Vector3.new(Config.Yards[yard], 3.3, Config.YardZ)
	return heli, heli + Vector3.new(9, -1.5, -6)
end

local function other(userId)
	if not others[userId] then
		local start = Vector3.new(0, -100, 0)
		others[userId] = { rig = Rig.new(), heli = start, magnet = start, toHeli = start, toMagnet = start }
	end
	return others[userId]
end

Remotes.State.OnClientEvent:Connect(function(userId, list, yard, onFoot, look)
	if userId == me.UserId then
		haul = list
		radius = Haul.radius(Items, haul)
		rig:setHaul(haul)
		rig:setLook(look)
		if not home then
			home = Vector3.new(Config.Yards[yard], 0, Config.YardZ)
			-- Only your own helicopter has a way in
			for _, door in map:WaitForChild("Yards"):GetChildren() do
				local prompt = door:FindFirstChild("Fly")
				if prompt then
					prompt.Enabled = door:GetAttribute("Yard") == yard
				end
			end
		end
		if onFoot ~= walking or not state then
			walking = onFoot
			state = Swing.new(home.X, home.Z)
			Hud.flying(not walking)
			if not walking then
				Talk.close()
				Hud.say("Hold GRAB (Space) over junk. DROP (E) on your pad, then LAND (F)", 7)
			end
		end
	elseif yard then
		local o = other(userId)
		o.rig:setHaul(list)
		o.rig:setLook(look)
		if onFoot then
			local heli, magnet = parked(yard)
			o.heli, o.magnet, o.toHeli, o.toMagnet = heli, magnet, heli, magnet
		end
	elseif others[userId] then
		others[userId].rig:destroy()
		others[userId] = nil
	end
end)

Remotes.Others.OnClientEvent:Connect(function(userId, heli, magnet)
	local o = other(userId)
	if o.heli.Y < 0 then
		o.heli, o.magnet = heli, magnet
	end
	o.toHeli, o.toMagnet = heli, magnet
end)

Remotes.Note.OnClientEvent:Connect(Hud.say)

local function release()
	Remotes.Release:FireServer()
end
Hud.drop.Activated:Connect(release)
local function land()
	Remotes.Land:FireServer()
end
Hud.land.Activated:Connect(land)
UserInputService.InputBegan:Connect(function(input, typing)
	if typing or walking then
		return -- on foot, E talks to people
	end
	if input.KeyCode == Enum.KeyCode.E or input.KeyCode == Enum.KeyCode.ButtonX then
		release()
	elseif input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonY then
		land()
	end
end)

local function down(...)
	for _, key in { ... } do
		if UserInputService:IsKeyDown(key) then
			return 1
		end
	end
	return 0
end

-- x is right, z is toward the camera
local function steer()
	local K = Enum.KeyCode
	local x = down(K.D, K.Right) - down(K.A, K.Left) + Hud.stick.X
	local z = down(K.S, K.Down) - down(K.W, K.Up) + Hud.stick.Y
	for _, pad in UserInputService:GetGamepadState(Enum.UserInputType.Gamepad1) do
		if pad.KeyCode == K.Thumbstick1 and pad.Position.Magnitude > 0.2 then
			x += pad.Position.X
			z -= pad.Position.Y
		end
	end
	local length = math.sqrt(x * x + z * z)
	if length > 1 then
		x, z = x / length, z / length
	end
	local lower = Hud.holding
		or UserInputService:IsKeyDown(K.Space)
		or UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, K.ButtonA)
	return x, z, lower
end

-- Bounces the ball off buildings. A hard hit knocks pieces off.
local lastCrash = 0
local function collide(magnet)
	for _, building in buildings:GetChildren() do
		local half = building.Size / 2
		local at = building.Position
		local nearest = Vector3.new(
			math.clamp(magnet.X, at.X - half.X, at.X + half.X),
			math.clamp(magnet.Y, at.Y - half.Y, at.Y + half.Y),
			math.clamp(magnet.Z, at.Z - half.Z, at.Z + half.Z)
		)
		local away = magnet - nearest
		if away.Magnitude < radius then
			-- Inside the building there is no "away", so head out from its middle
			local normal = away.Magnitude > 0.01 and away.Unit or (magnet - at).Unit
			local flat = Vector2.new(normal.X, normal.Z)
			if flat.Magnitude < 0.3 then
				flat = Vector2.new(magnet.X - at.X, magnet.Z - at.Z)
			end
			flat = flat.Unit
			local speed = -((state.vx + state.ovx) * flat.X + (state.vz + state.ovz) * flat.Y)
			local depth = radius - away.Magnitude
			state.ox += flat.X * depth
			state.oz += flat.Y * depth
			if speed > 0 then
				state.ovx += flat.X * speed * 1.4
				state.ovz += flat.Y * speed * 1.4
			end
			if speed > Config.CrashSpeed and os.clock() - lastCrash > 1 and #haul > 0 then
				lastCrash = os.clock()
				Remotes.Crash:FireServer()
			end
		end
	end
end

local asked = {} -- item parts already asked for
local function touch(magnet)
	for _, part in items:GetChildren() do
		local id = part:GetAttribute("Item")
		local reach = radius + math.max(part.Size.X, part.Size.Z) / 2 + 2
		if id and (part.Position - magnet).Magnitude < reach and os.clock() - (asked[part] or 0) > 0.5 then
			asked[part] = os.clock()
			local owner = part:GetAttribute("Owner")
			if owner and owner ~= me.UserId and workspace:GetServerTimeNow() < part:GetAttribute("OwnerUntil") then
				continue
			end
			local blocked = Stats.blocked(Items[id], #haul, Talk.levels)
			if blocked then
				Hud.say(`{Items[id].name} {blocked}`, 1.5)
			else
				Remotes.Grab:FireServer(part)
				return -- one at a time, so the next one sees the bigger haul
			end
		end
	end
end

local camera = workspace.CurrentCamera
local shake, lastReport = 0, 0
local framed -- the character the camera has already been put behind

RunService.RenderStepped:Connect(function(dt)
	dt = math.min(dt, 0.1)
	for _, o in others do
		local blend = 1 - math.exp(-dt * 12)
		o.heli = o.heli:Lerp(o.toHeli, blend)
		o.magnet = o.magnet:Lerp(o.toMagnet, blend)
		o.rig:update(dt, o.heli, o.magnet)
	end
	if not state then
		return
	end
	if walking then
		local heli, magnet = parked(table.find(Config.Yards, home.X))
		rig:update(0, heli, magnet)
		camera.CameraType = Enum.CameraType.Custom
		local humanoid = me.Character and me.Character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			camera.CameraSubject = humanoid
			local root = me.Character.PrimaryPart
			-- A new character is moved to the airfield a moment after it appears
			if framed ~= humanoid and root and root.Position.Z > Config.YardZ then
				framed = humanoid
				camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(0, 7, -16), root.Position + Vector3.new(0, 1, 0))
			end
		end
		return
	end

	local x, z, lower = steer()
	Swing.step(state, dt, x, z, lower, Haul.mass(Items, haul), Stats.config(Config, Talk.levels, Helis))
	local before = lastCrash
	collide(Vector3.new(Swing.magnet(state, Config.Cruise, radius)))
	if lastCrash ~= before then
		shake = 1
	end

	local heli = Vector3.new(state.x, Config.Cruise, state.z)
	local magnet = Vector3.new(Swing.magnet(state, Config.Cruise, radius))
	rig:update(dt, heli, magnet)
	touch(magnet)

	if os.clock() - lastReport > 1 / 15 then
		lastReport = os.clock()
		Remotes.Report:FireServer(heli, magnet)
	end

	shake = math.max(0, shake - dt * 2)
	local jitter = Vector3.new(math.random() - 0.5, math.random() - 0.5, 0) * shake * 5
	camera.CameraType = Enum.CameraType.Scriptable
	local focus = Vector3.new(state.x, 25, state.z)
	camera.CFrame = CFrame.lookAt(focus + Vector3.new(0, 90, 85) + jitter, focus + jitter)

	Hud.haul.Text = #haul == 0 and "Grab something!"
		or `{#haul} {#haul == 1 and "thing" or "things"}  x{string.format("%.2f", Haul.multiplier(haul, Config.BonusPerItem))}  =  ${Stats.pay(Haul.value(Items, haul, Config.BonusPerItem), Talk.levels)}`
	-- Measured from the magnet, as the server does: it can swing well clear of the helicopter
	local away = Vector2.new(home.X - magnet.X, home.Z - magnet.Z)
	Hud.land.Visible = #haul == 0 and away.Magnitude < Config.YardRadius
	if away.Magnitude < Config.YardRadius then
		Hud.home.Text = #haul > 0 and "HOME! DROP IT" or "Your yard"
	else
		local side = math.abs(away.X) > math.abs(away.Y) and (away.X > 0 and "right" or "left") or (away.Y > 0 and "down" or "up")
		Hud.home.Text = `Yard: {math.floor(away.Magnitude)} studs {side}`
	end
end)

Remotes.Ready:FireServer()
