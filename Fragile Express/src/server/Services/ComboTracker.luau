--[[
	ComboTracker (part of CrewService in the design doc)
	Catch Net and catch-and-relay combos.

	Catch Net: every player gets a "Catch Net" Tool. While it is equipped, a
	package from your crew that passes within Config.Catch.Radius studs of you
	in mid-air (before it has touched anything) is caught and held in front of
	you with no damage. Then either:
	  - click (activate the net) to set it down gently. Inside the Drop Zone
	    that counts as Perfect (design doc: "a catch counts as Perfect").
	  - within Config.Catch.RelayWindow seconds, get into a Relay Slingshot and
	    fire it again. Each relay adds a combo link: +25% pay, max 4 links.
	A drop (Missed) or a Broken result ends the combo and its bonus.

	Remote ComboUpdated (S->C, every crew member):
	  { Event = "Catch" | "Relay" | "SetDown" | "End", Links, PackageName,
	    UserId, RelayDeadline? (server time), Result? }
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterPack = game:GetService("StarterPack")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local CrewService = require(script.Parent.CrewService)
local PackageService = require(script.Parent.PackageService)

local ComboTracker = {}

local NET_NAME = "Catch Net"
local DEFAULT_WALKSPEED = 16

local lastPos: { [string]: Vector3 } = {}
local slowed: { [Player]: boolean } = {}

local function crewOf(player: Player): { Player }
	return CrewService.GetMembers(CrewService.GetHost(player))
end

function ComboTracker.Broadcast(player: Player, info: any)
	for _, m in crewOf(player) do
		Remotes.Get("ComboUpdated"):FireClient(m, info)
	end
end

-- Can this player relay the package they hold right now?
function ComboTracker.CanRelay(player: Player): boolean
	local held = PackageService.GetHeld(player)
	return held ~= nil and os.clock() - held.CaughtAt <= Config.Catch.RelayWindow
end

local function makeNet(): Tool
	local tool = Instance.new("Tool")
	tool.Name = NET_NAME
	tool.CanBeDropped = false
	tool.ToolTip = "Catch packages mid-air. Click to set one down."
	tool.TextureId = ""
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.3, 0.3, 4)
	handle.Color = Color3.fromRGB(140, 100, 60)
	handle.CanCollide = false
	handle.Massless = true
	handle.Parent = tool
	local hoop = Instance.new("Part")
	hoop.Name = "Hoop"
	hoop.Shape = Enum.PartType.Cylinder
	hoop.Size = Vector3.new(0.2, 3, 3)
	hoop.Color = Color3.fromRGB(240, 240, 240)
	hoop.Material = Enum.Material.Fabric
	hoop.Transparency = 0.35
	hoop.CanCollide = false
	hoop.Massless = true
	hoop.CFrame = handle.CFrame * CFrame.new(0, 0, -3) * CFrame.Angles(0, 0, math.rad(90))
	hoop.Parent = tool
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = handle
	weld.Part1 = hoop
	weld.Parent = hoop
	tool.Grip = CFrame.new(0, 0, 1.2)
	return tool
end

local function hookNet(tool: Tool)
	if tool:GetAttribute("Hooked") then
		return
	end
	tool:SetAttribute("Hooked", true)
	tool.Activated:Connect(function()
		local character = tool.Parent
		local player = character and Players:GetPlayerFromCharacter(character)
		if not player then
			return
		end
		local held = PackageService.GetHeld(player)
		if held and PackageService.SetDown(player) then
			ComboTracker.Broadcast(player, {
				Event = "SetDown",
				Links = held.ComboLinks,
				PackageName = held.Order.PackageName,
				UserId = player.UserId,
			})
		end
	end)
end

local function giveNet(player: Player)
	local backpack = player:FindFirstChildOfClass("Backpack")
	if backpack and not backpack:FindFirstChild(NET_NAME) and not (player.Character and player.Character:FindFirstChild(NET_NAME)) then
		local tool = makeNet()
		hookNet(tool)
		tool.Parent = backpack
	end
end

-- Distance from point p to segment a-b.
local function segDistance(p: Vector3, a: Vector3, b: Vector3): number
	local ab = b - a
	local len2 = ab:Dot(ab)
	if len2 < 1e-6 then
		return (p - a).Magnitude
	end
	local t = math.clamp((p - a):Dot(ab) / len2, 0, 1)
	return (p - (a + ab * t)).Magnitude
end

local function catchers(): { { Player: Player, Point: Vector3 } }
	local list = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if
			root
			and humanoid
			and humanoid.Health > 0
			and character:FindFirstChild(NET_NAME)
			and player:GetAttribute("OperatingLauncher") == ""
			and not player:GetAttribute("Ragdolled")
			and not PackageService.GetHeld(player)
		then
			table.insert(list, { Player = player, Point = root.Position + Vector3.new(0, 1.5, 0) })
		end
	end
	return list
end

local function step()
	local now = os.clock()
	local nets = catchers()
	local seen = {}
	for id, record in PackageService.GetActive() do
		seen[id] = true
		local part = record.Part
		local pos = part.Position
		local prev = lastPos[id] or pos
		lastPos[id] = pos
		if #nets == 0 or record.Done or record.Carrier or record.Integrity.FirstTouch then
			continue
		end
		if now - record.LaunchedAt < Config.Catch.MinFlightTime then
			continue
		end
		local host = CrewService.GetHost(record.Launcher)
		for _, net in nets do
			if CrewService.GetHost(net.Player) ~= host then
				continue
			end
			if segDistance(net.Point, prev, pos) <= Config.Catch.Radius then
				if PackageService.Catch(record, net.Player) then
					ComboTracker.Broadcast(net.Player, {
						Event = "Catch",
						Links = record.ComboLinks,
						PackageName = record.Order.PackageName,
						UserId = net.Player.UserId,
						RelayDeadline = workspace:GetServerTimeNow() + Config.Catch.RelayWindow,
					})
				end
				break
			end
		end
	end
	for id in lastPos do
		if not seen[id] then
			lastPos[id] = nil
		end
	end

	-- Holding a package slows you down a little.
	for _, player in Players:GetPlayers() do
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if not humanoid then
			continue
		end
		local holding = PackageService.GetHeld(player) ~= nil
		if holding and not slowed[player] then
			slowed[player] = true
			humanoid.WalkSpeed = Config.Catch.HoldWalkSpeed
		elseif not holding and slowed[player] then
			slowed[player] = nil
			humanoid.WalkSpeed = DEFAULT_WALKSPEED
		end
	end
end

function ComboTracker.Init()
	-- The net lives in StarterPack so it comes back after every respawn.
	local template = StarterPack:FindFirstChild(NET_NAME)
	if not template then
		template = makeNet()
		template.Parent = StarterPack
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function()
			slowed[player] = nil
			task.defer(function()
				local backpack = player:FindFirstChildOfClass("Backpack")
				local net = backpack and backpack:FindFirstChild(NET_NAME)
				if net then
					hookNet(net :: Tool)
				else
					giveNet(player)
				end
			end)
		end)
		if player.Character then
			giveNet(player)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, p in Players:GetPlayers() do
		onPlayer(p)
	end
	Players.PlayerRemoving:Connect(function(p)
		slowed[p] = nil
	end)
	RunService.Heartbeat:Connect(step)
end

return ComboTracker
