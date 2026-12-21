--[[
	OnboardingFlow (design doc "Instant first launch")
	A brand-new player spawns already standing at a loaded Slingshot with a Box
	of Socks in it, aimed at a hay-field Drop Zone about 60 studs away. No
	tutorial text: the client (FragileUI Onboarding) shows a bouncing arrow on
	the launch button, a glowing power meter and a big ring on the target.

	  - The aim is locked on the target for the first order.
	  - The first shot's power is quietly pulled toward the ideal power
	    (Config.Onboarding.PowerAssist), so a rough release still lands.
	  - The first delivery is always at least Good (OrderService, Tutorial orders).
	  - After it, the camera pans to the Order Board and the board opens.

	Map setup: Launcher models with attribute Onboarding = true (the spawn-side
	training Slingshots), and a DropZone with TutorialOnly = true (the hay field,
	never offered on the Order Board).

	Player attributes: Onboarding (bool), OnboardingIdealPower (number while
	the first order is active), LockedYaw / LockedPitch (LauncherSystem).
	Remote OnboardingStep(step, info): "Start" { Target, Launcher }, "Launched",
	"Done" { Board }.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local LaunchMath = require(ReplicatedStorage.Shared.LaunchMath)
local DataService = require(script.Parent.DataService)
local CrewService = require(script.Parent.CrewService)
local UpgradeService = require(script.Parent.UpgradeService)
local OrderService = require(script.Parent.OrderService)
local LauncherSystem = require(script.Parent.LauncherSystem)
local DropZone = require(script.Parent.DropZone)

local OnboardingFlow = {}

local TUTORIAL_PACKAGE = "Socks"

-- Studio only: replay the tutorial once per session even for a saved profile.
local doneThisSession: { [Player]: boolean } = {}

local function needsOnboarding(player: Player): boolean
	local p = DataService.Get(player)
	if not (Config.Onboarding.Enabled and p ~= nil and CrewService.IsHost(player)) or doneThisSession[player] then
		return false
	end
	if Config.Onboarding.ReplayInStudio and RunService:IsStudio() then
		return true
	end
	return not p.Onboarded and p.Deliveries == 0
end

local function trainingLaunchers(): { Model }
	local list = {}
	for _, m in CollectionService:GetTagged(Config.Tags.Launcher) do
		if m:IsA("Model") and m:GetAttribute("Onboarding") == true and m:IsDescendantOf(workspace) then
			table.insert(list, m)
		end
	end
	table.sort(list, function(a, b)
		return a.Name < b.Name
	end)
	return list
end

local function tutorialZone(near: Vector3): BasePart?
	local best, bestDist = nil, math.huge
	for _, part in DropZone.GetAll() do
		if part:GetAttribute("TutorialOnly") then
			local d = (part.Position - near).Magnitude
			if d < bestDist then
				best, bestDist = part, d
			end
		end
	end
	return best
end

-- Horizontal distance reached by speed v at angle theta, starting h studs above the landing height.
local function rangeAt(v: number, theta: number, h: number): number
	local g = workspace.Gravity
	local vs, vc = v * math.sin(theta), v * math.cos(theta)
	return vc / g * (vs + math.sqrt(math.max(0, vs * vs + 2 * g * h)))
end

-- Power (0..1) that lands at `target` for this launcher, aim and player.
local function idealPower(player: Player, model: Model, yaw: number, pitch: number, target: Vector3): number
	local base = model:FindFirstChild("Base") :: BasePart
	local barrel = model:FindFirstChild("Barrel") :: BasePart
	local pivot = base.CFrame:PointToObjectSpace(barrel.Position)
	local muzzle = LaunchMath.Muzzle(LaunchMath.BarrelCFrame(base.CFrame, pivot, yaw, pitch), barrel.Size.Z)
	local flat = Vector2.new(target.X - muzzle.Position.X, target.Z - muzzle.Position.Z).Magnitude
	local h = muzzle.Position.Y - target.Y
	local tier = model:GetAttribute("Tier") or "Slingshot"
	local vMax = LaunchMath.MaxSpeed(tier, UpgradeService.PowerRangeMultiplier(player))
	local theta = math.rad(pitch)
	local lo, hi = Config.Launcher.MinPower, 1
	for _ = 1, 30 do
		local mid = (lo + hi) / 2
		-- Aim a little short: a soft pad bounce carries it to the middle.
		if rangeAt(vMax * mid, theta, h) < flat * 0.92 then
			lo = mid
		else
			hi = mid
		end
	end
	return (lo + hi) / 2
end

local function clear(player: Player)
	player:SetAttribute("Onboarding", false)
	player:SetAttribute("OnboardingTarget", nil)
	player:SetAttribute("OnboardingLauncher", nil)
	player:SetAttribute("OnboardingIdealPower", nil)
	LauncherSystem.LockAim(player, nil, nil)
end

local starting: { [Player]: boolean } = {}
local startInfo: { [Player]: any } = {}

local function startNow(player: Player)
	local character = player.Character
	local root = character and character:WaitForChild("HumanoidRootPart", 5)
	if not root or not player.Parent then
		return
	end
	local launcher: Model? = nil
	for _, m in trainingLaunchers() do
		if LauncherSystem.IsFree(m) then
			launcher = m
			break
		end
	end
	if not launcher then
		return -- all training Slingshots busy: they play normally from the board
	end
	local base = launcher:FindFirstChild("Base") :: BasePart
	local zonePart = tutorialZone(base.Position)
	if not zonePart then
		return
	end
	local order = OrderService.StartTutorial(player, TUTORIAL_PACKAGE, zonePart)
	if not order or not order.Tutorial then
		return
	end

	local look = base.CFrame:PointToObjectSpace(zonePart.Position)
	local yaw = math.deg(math.atan2(-look.X, -look.Z))
	local pitch = Config.Onboarding.Pitch
	yaw, pitch = LaunchMath.ClampAim(yaw, pitch)

	player:SetAttribute("Onboarding", true)
	player:SetAttribute("OnboardingIdealPower", idealPower(player, launcher, yaw, pitch, zonePart.Position - Vector3.new(0, zonePart.Size.Y / 2, 0)))
	LauncherSystem.LockAim(player, yaw, pitch)
	if not LauncherSystem.Enter(player, launcher) then
		clear(player)
		return
	end
	-- Attributes too, so a client whose UI loads after this still shows the hints.
	local ground = zonePart.Position - Vector3.new(0, zonePart.Size.Y / 2, 0)
	player:SetAttribute("OnboardingTarget", ground)
	player:SetAttribute("OnboardingLauncher", launcher:GetAttribute("LauncherId"))
	startInfo[player] = { Target = ground, Launcher = launcher }
	Remotes.Get("OnboardingStep"):FireClient(player, "Start", startInfo[player])
end

local function start(player: Player)
	if starting[player] or not needsOnboarding(player) or player:GetAttribute("Onboarding") then
		return
	end
	starting[player] = true
	local ok, err = pcall(startNow, player)
	starting[player] = nil
	if not ok then
		warn("[OnboardingFlow] start failed:", err)
	end
end

local function finish(player: Player)
	doneThisSession[player] = true
	clear(player)
	DataService.Update(player, function(p)
		p.Onboarded = true
	end)
	local board = CollectionService:GetTagged(Config.Tags.OrderBoard)[1]
	local boardPart = board and (if board:IsA("BasePart") then board else (board :: Model).PrimaryPart)
	Remotes.Get("OnboardingStep"):FireClient(player, "Done", { Board = boardPart and boardPart.Position })
	task.delay(Config.Onboarding.BoardPanDelay, function()
		if player.Parent then
			OrderService.Broadcast(CrewService.GetHost(player))
			Remotes.Get("OpenOrderBoard"):FireClient(player)
		end
	end)
end

function OnboardingFlow.Init()
	OrderService.OnResolved = function(host, order, resultName)
		local player = order.AcceptedBy
		if not (order.Tutorial and player and player.Parent) then
			return
		end
		if resultName ~= "Missed" then
			startInfo[player] = nil
			finish(player)
		elseif player:GetAttribute("Onboarding") and startInfo[player] then
			-- Missed the first shot: show the ring and arrow again for another go.
			task.delay(1.5, function()
				if player.Parent and player:GetAttribute("Onboarding") and startInfo[player] then
					Remotes.Get("OnboardingStep"):FireClient(player, "Start", startInfo[player])
				end
			end)
		end
	end
	LauncherSystem.OnFired = function(player)
		if player:GetAttribute("Onboarding") then
			Remotes.Get("OnboardingStep"):FireClient(player, "Launched", {})
		end
	end

	local function onPlayer(player: Player)
		player:SetAttribute("Onboarding", false)
		player.CharacterAdded:Connect(function()
			task.wait(0.3) -- let the character settle at the spawn
			if player.Parent and DataService.WaitFor(player) then
				start(player)
			end
		end)
		if player.Character then
			task.spawn(function()
				if DataService.WaitFor(player) then
					start(player)
				end
			end)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, p in Players:GetPlayers() do
		onPlayer(p)
	end
	Players.PlayerRemoving:Connect(function(p)
		starting[p] = nil
		startInfo[p] = nil
		doneThisSession[p] = nil
	end)

	-- Dropping the tutorial order (or joining a crew) ends the special aim.
	task.spawn(function()
		while true do
			task.wait(1)
			for _, p in Players:GetPlayers() do
				if p:GetAttribute("Onboarding") then
					local o = OrderService.GetActive(p)
					if not (o and o.Tutorial) then
						clear(p)
					end
				end
			end
		end
	end)
end

return OnboardingFlow
