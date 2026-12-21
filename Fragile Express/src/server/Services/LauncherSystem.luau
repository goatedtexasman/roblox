--[[
	LauncherSystem (server)
	Server-authoritative launcher: the server owns aim limits, the power value
	at release, cooldowns and the launch velocity. The client only sends input.

	Launcher setup (Workspace): a Model tagged "Launcher" with
	  Base   (anchored BasePart, the model's PrimaryPart; faces the firing direction with its -Z)
	  Barrel (anchored BasePart; points along its -Z; turns around its own centre)
	  Attribute Tier = "Slingshot" | "Cannon" | "MegaCannon"  (default Slingshot)

	Remote: LaunchRequest(action, arg)
	  "Charge"            start the power meter
	  "Release", t        fire; t = client's workspace:GetServerTimeNow() at release
	  "Cancel"            stop charging without firing
	  "Exit"              leave the launcher
	  "Mode", m           "Package" | "Self"
	Remote (unreliable): AimLauncher(yaw, pitch) in degrees

	Player attributes (for UI):
	  OperatingLauncher: string   LauncherId, "" when not operating
	  LaunchMode: string          "Package" | "Self"
	  Charging: boolean
	  ChargeStart: number         server time; meter = LaunchMath.PowerAt(GetServerTimeNow() - ChargeStart)
	  LaunchMaxSpeed: number      full-power speed for the preview arc
	  PreviewFraction: number     share of the arc to draw (Aim Assist)
	  LauncherReadyAt: number     server time the launcher can fire again
	Launcher model attributes: LauncherId, Tier, OperatorUserId (0 = free), Yaw, Pitch, ReadyAt
]]

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local LaunchMath = require(ReplicatedStorage.Shared.LaunchMath)
local CrewService = require(script.Parent.CrewService)
local UpgradeService = require(script.Parent.UpgradeService)
local OrderService = require(script.Parent.OrderService)
local PackageService = require(script.Parent.PackageService)
local RagdollService = require(script.Parent.RagdollService)
local ComboTracker = require(script.Parent.ComboTracker)

local LauncherSystem = {}

-- Set by OnboardingFlow: (player, packageId?) -> () after every successful fire.
LauncherSystem.OnFired = nil :: ((Player, string?) -> ())?

-- Relay Slingshot: the caught package a player brought in within the window.
local relayArmed: { [Player]: any } = {}

type LauncherState = {
	Model: Model,
	Base: BasePart,
	Barrel: BasePart,
	Pivot: Vector3, -- barrel centre in Base space
	Operator: Player?,
	LastAim: number,
}

local launchers: { [string]: LauncherState } = {}
local operating: { [Player]: LauncherState } = {}

local function notify(player: Player, text: string, kind: string)
	Remotes.Get("Notify"):FireClient(player, text, kind)
end

local function tierOf(state: LauncherState): string
	local tier = state.Model:GetAttribute("Tier")
	return if type(tier) == "string" and Config.LauncherTiers[tier] then tier else "Slingshot"
end

local function setAim(state: LauncherState, yaw: number, pitch: number)
	yaw, pitch = LaunchMath.ClampAim(yaw, pitch)
	state.Model:SetAttribute("Yaw", yaw)
	state.Model:SetAttribute("Pitch", pitch)
	state.Barrel.CFrame = LaunchMath.BarrelCFrame(state.Base.CFrame, state.Pivot, yaw, pitch)
end

local function refreshPlayerStats(player: Player, state: LauncherState)
	player:SetAttribute("LaunchMaxSpeed", LaunchMath.MaxSpeed(tierOf(state), UpgradeService.PowerRangeMultiplier(player)))
	-- Onboarding shows the whole arc so the first shot is readable.
	local fraction = if player:GetAttribute("Onboarding") then 1 else UpgradeService.PreviewFraction(player)
	player:SetAttribute("PreviewFraction", fraction)
end

-- OnboardingFlow: hold the aim on a fixed yaw/pitch until unlocked (nil).
function LauncherSystem.LockAim(player: Player, yaw: number?, pitch: number?)
	player:SetAttribute("LockedYaw", yaw)
	player:SetAttribute("LockedPitch", pitch)
	local state = operating[player]
	if state and yaw and pitch then
		setAim(state, yaw, pitch)
	end
end

local function stopCharge(player: Player)
	player:SetAttribute("Charging", false)
	player:SetAttribute("ChargeStart", 0)
end

local function getRoot(player: Player): BasePart?
	local character = player.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

function LauncherSystem.Exit(player: Player)
	local state = operating[player]
	if not state then
		return
	end
	operating[player] = nil
	relayArmed[player] = nil
	state.Operator = nil
	state.Model:SetAttribute("OperatorUserId", 0)
	stopCharge(player)
	player:SetAttribute("OperatingLauncher", "")
	local root = getRoot(player)
	if root then
		root.Anchored = false
	end
	local prompt = state.Base:FindFirstChild("UsePrompt") :: ProximityPrompt?
	if prompt then
		prompt.Enabled = true
	end
end

local function enter(player: Player, state: LauncherState)
	if state.Operator then
		notify(player, "Someone is already using this launcher.", "bad")
		return
	end
	local tier = tierOf(state)
	if not CrewService.OwnsLauncher(player, tier) then
		notify(player, `Your company doesn't own a {Config.LauncherTiers[tier].DisplayName} yet.`, "bad")
		return
	end
	if RagdollService.IsRagdolled(player) then
		return
	end
	-- Holding a caught package: only a Relay Slingshot, and only within the window.
	local held = PackageService.GetHeld(player)
	local armed = nil
	if held then
		if not Config.LauncherTiers[tier].RelayOnly then
			notify(player, "Set the package down first (click with the Catch Net), or relay it from a Relay Slingshot.", "bad")
			return
		end
		if not ComboTracker.CanRelay(player) then
			notify(player, "Too slow to relay! Set the package down gently instead.", "bad")
			return
		end
		armed = held
	end
	LauncherSystem.Exit(player)
	local root = getRoot(player)
	if not root then
		return
	end
	operating[player] = state
	relayArmed[player] = armed
	if armed then
		player:SetAttribute("LaunchMode", "Package")
	end
	state.Operator = player
	state.Model:SetAttribute("OperatorUserId", player.UserId)
	player:SetAttribute("OperatingLauncher", state.Model:GetAttribute("LauncherId"))
	if player:GetAttribute("LaunchMode") == nil then
		player:SetAttribute("LaunchMode", "Package")
	end
	refreshPlayerStats(player, state)

	-- Stand the player behind the launcher, facing the firing direction.
	local behind = state.Base.CFrame * CFrame.new(0, 0, state.Base.Size.Z / 2 + 3)
	local character = player.Character :: Model
	character:PivotTo(CFrame.new(behind.Position + Vector3.new(0, 3, 0)) * behind.Rotation)
	root.Anchored = true

	local prompt = state.Base:FindFirstChild("UsePrompt") :: ProximityPrompt?
	if prompt then
		prompt.Enabled = false
	end
	local lockedYaw, lockedPitch = player:GetAttribute("LockedYaw"), player:GetAttribute("LockedPitch")
	if type(lockedYaw) == "number" and type(lockedPitch) == "number" then
		setAim(state, lockedYaw, lockedPitch)
	end
end

-- OnboardingFlow: put a player straight into a launcher. Returns success.
function LauncherSystem.Enter(player: Player, model: Model): boolean
	local id = model:GetAttribute("LauncherId")
	local state = id and launchers[id]
	if not state then
		return false
	end
	enter(player, state)
	return operating[player] == state
end

function LauncherSystem.IsFree(model: Model): boolean
	local id = model:GetAttribute("LauncherId")
	local state = id and launchers[id]
	return state ~= nil and state.Operator == nil
end

local function fire(player: Player, state: LauncherState, power: number)
	local mode = player:GetAttribute("LaunchMode") or "Package"
	local yaw = state.Model:GetAttribute("Yaw") or 0
	local pitch = state.Model:GetAttribute("Pitch") or 45
	local barrelCF = LaunchMath.BarrelCFrame(state.Base.CFrame, state.Pivot, yaw, pitch)
	local muzzle = LaunchMath.Muzzle(barrelCF, state.Barrel.Size.Z)
	local tier = tierOf(state)
	local speed = LaunchMath.MaxSpeed(tier, UpgradeService.PowerRangeMultiplier(player)) * power
	local velocity = barrelCF.LookVector * speed

	local order = OrderService.GetActive(player)
	local packageFree = order ~= nil and not PackageService.IsOrderInFlight(order.Id)
	local typeDef = order and Config.PackageData[order.PackageType]
	if packageFree and typeDef.Rule == "NeedsCannon" and Config.LauncherTiers[tier].Order < Config.LauncherTiers.Cannon.Order then
		notify(player, `The {typeDef.DisplayName} needs a Cannon or better.`, "bad")
		return false
	end
	local relayOnly = Config.LauncherTiers[tier].RelayOnly == true
	local armed = relayArmed[player]
	if armed and (armed.Done or armed.Catcher ~= player) then
		armed = nil
		relayArmed[player] = nil
	end
	if PackageService.GetHeld(player) and not armed then
		notify(player, "Set the package down first.", "bad")
		return false
	end

	local packageId = nil
	if armed and mode == "Package" then
		-- Relay: fire the caught package again for a combo link.
		relayArmed[player] = nil
		PackageService.Relaunch(armed, muzzle, velocity)
		packageId = armed.Id
		ComboTracker.Broadcast(player, {
			Event = "Relay",
			Links = armed.ComboLinks,
			PackageName = armed.Order.PackageName,
			UserId = player.UserId,
		})
	elseif relayOnly and mode == "Package" then
		notify(player, "Relay Slingshots fire packages you just caught. Catch one with your Catch Net!", "info")
		return false
	elseif mode == "Self" and armed then
		notify(player, "Switch to Package to relay what you're holding.", "bad")
		return false
	elseif mode == "Self" then
		LauncherSystem.Exit(player)
		velocity *= Config.Launcher.SelfLaunchSpeedMultiplier
		-- Start a little past the muzzle so the body clears the barrel.
		if not RagdollService.Launch(player, muzzle * CFrame.new(0, 0, -3), velocity) then
			return false
		end
		-- Courier: carry the crew's order if it is waiting to be launched.
		if packageFree then
			local integrity = order.Integrity + UpgradeService.BonusIntegrity(player)
			local record = PackageService.Spawn(player, order, muzzle, integrity)
			PackageService.Attach(record, player)
			packageId = record.Id
			order.Attempts += 1
		end
	else
		if not order then
			notify(player, "Take an order at the Order Board first, or switch to Self launch.", "bad")
			return false
		end
		if not packageFree then
			notify(player, "Your crew's package is already in the air!", "bad")
			return false
		end
		local integrity = order.Integrity + UpgradeService.BonusIntegrity(player)
		local record = PackageService.Spawn(player, order, muzzle, integrity)
		PackageService.Launch(record, velocity)
		packageId = record.Id
		order.Attempts += 1
	end

	local readyAt = workspace:GetServerTimeNow() + UpgradeService.Cooldown(player)
	state.Model:SetAttribute("ReadyAt", readyAt)
	player:SetAttribute("LauncherReadyAt", readyAt)
	Remotes.Get("Launched"):FireAllClients({
		Launcher = state.Model,
		UserId = player.UserId,
		Mode = mode,
		Power = power,
		Velocity = velocity,
		PackageId = packageId,
	})
	if packageId then
		OrderService.Broadcast(CrewService.GetHost(player))
	end
	local cb = LauncherSystem.OnFired
	if cb then
		task.spawn(cb, player, packageId)
	end
	return true
end

local function onLaunchRequest(player: Player, action: any, arg: any)
	local state = operating[player]
	if action == "Mode" then
		if arg == "Package" or arg == "Self" then
			player:SetAttribute("LaunchMode", arg)
		end
		return
	end
	if action == "Exit" then
		LauncherSystem.Exit(player)
		return
	end
	if not state then
		return
	end
	local now = workspace:GetServerTimeNow()
	if action == "Charge" then
		if player:GetAttribute("Charging") then
			return
		end
		local readyAt = state.Model:GetAttribute("ReadyAt") or 0
		if now < readyAt then
			notify(player, `Reloading... {string.format("%.1f", readyAt - now)}s`, "info")
			return
		end
		refreshPlayerStats(player, state)
		player:SetAttribute("ChargeStart", now)
		player:SetAttribute("Charging", true)
	elseif action == "Release" then
		if not player:GetAttribute("Charging") then
			return
		end
		local start = player:GetAttribute("ChargeStart") or now
		-- Trust the client's release time only within 250 ms of ours, which
		-- makes the meter feel exact on normal ping without allowing cheating.
		local releaseAt = if type(arg) == "number" then math.clamp(arg, now - 0.25, now) else now
		releaseAt = math.max(releaseAt, start)
		stopCharge(player)
		local power = LaunchMath.PowerAt(releaseAt - start)
		-- OnboardingFlow's invisible help on the very first shot.
		local ideal = player:GetAttribute("OnboardingIdealPower")
		if type(ideal) == "number" then
			power += (ideal - power) * Config.Onboarding.PowerAssist
		end
		fire(player, state, power)
	elseif action == "Cancel" then
		stopCharge(player)
	end
end

local function onAim(player: Player, yaw: any, pitch: any)
	local state = operating[player]
	if not state or type(yaw) ~= "number" or type(pitch) ~= "number" then
		return
	end
	if yaw ~= yaw or pitch ~= pitch then -- NaN
		return
	end
	if player:GetAttribute("LockedYaw") ~= nil then
		return -- OnboardingFlow holds the aim
	end
	local now = os.clock()
	if now - state.LastAim < 1 / 30 then
		return
	end
	state.LastAim = now
	setAim(state, yaw, pitch)
end

local function register(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local base = model:FindFirstChild("Base") :: BasePart?
	local barrel = model:FindFirstChild("Barrel") :: BasePart?
	if not (base and barrel) then
		warn("[LauncherSystem] Launcher model needs Base and Barrel parts:", model:GetFullName())
		return
	end
	local id = model:GetAttribute("LauncherId")
	if type(id) ~= "string" or launchers[id] then
		id = HttpService:GenerateGUID(false)
		model:SetAttribute("LauncherId", id)
	end
	model.PrimaryPart = base
	base.Anchored = true
	barrel.Anchored = true
	local state: LauncherState = {
		Model = model,
		Base = base,
		Barrel = barrel,
		Pivot = base.CFrame:PointToObjectSpace(barrel.Position),
		Operator = nil,
		LastAim = 0,
	}
	launchers[id] = state
	model:SetAttribute("Tier", tierOf(state))
	model:SetAttribute("OperatorUserId", 0)
	model:SetAttribute("ReadyAt", 0)
	setAim(state, 0, 45)

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "UsePrompt"
	prompt.ActionText = "Use"
	prompt.ObjectText = Config.LauncherTiers[tierOf(state)].DisplayName
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt.Parent = base
	prompt.Triggered:Connect(function(player)
		enter(player, state)
	end)
end

function LauncherSystem.Init()
	for _, m in CollectionService:GetTagged(Config.Tags.Launcher) do
		register(m)
	end
	CollectionService:GetInstanceAddedSignal(Config.Tags.Launcher):Connect(register)

	Remotes.Get("LaunchRequest").OnServerEvent:Connect(onLaunchRequest)
	Remotes.Get("AimLauncher").OnServerEvent:Connect(onAim)

	Players.PlayerRemoving:Connect(function(player)
		LauncherSystem.Exit(player)
		relayArmed[player] = nil
	end)
	Players.PlayerAdded:Connect(function(player)
		player:SetAttribute("OperatingLauncher", "")
		player:SetAttribute("LaunchMode", "Package")
		player:SetAttribute("Charging", false)
		player:SetAttribute("LauncherReadyAt", 0)
		player.CharacterRemoving:Connect(function()
			LauncherSystem.Exit(player)
		end)
	end)

	-- Kick operators who wandered off or died; cancel stuck charges.
	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc < 0.25 then
			return
		end
		acc = 0
		local now = workspace:GetServerTimeNow()
		for player, state in operating do
			local root = getRoot(player)
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			if not root or not humanoid or humanoid.Health <= 0 or (root.Position - state.Base.Position).Magnitude > Config.Launcher.UseRange then
				LauncherSystem.Exit(player)
			elseif player:GetAttribute("Charging") and now - (player:GetAttribute("ChargeStart") or now) > Config.Launcher.MaxChargeTime then
				stopCharge(player)
			end
		end
	end)
end

return LauncherSystem
