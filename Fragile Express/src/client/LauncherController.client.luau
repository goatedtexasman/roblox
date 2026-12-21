--[[
	LauncherController (LauncherSystem client controller)
	While the local player operates a launcher:
	  - aim follows the camera (sent to the server ~15 times a second)
	  - hold Launch (mouse / Space / R2) to charge, release to fire. Touch has no
	    binding here: the UI's PowerMeter buttons send the same LaunchRequest
	    actions, and the server ignores a duplicate Charge or Release.
	  - F / ButtonY toggles Package and Self launch, X / ButtonB exits
	  - draws the Trajectory Preview (first PreviewFraction of the arc)

	The power meter itself is UI's job: read the player's ChargeStart attribute
	and call LaunchMath.PowerAt(workspace:GetServerTimeNow() - ChargeStart).
]]

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LaunchMath = require(Shared:WaitForChild("LaunchMath"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera

local launchRequest = Remotes.Get("LaunchRequest")
local aimRemote = Remotes.Get("AimLauncher")

-- GUESS: looking level with the camera gives a 30 degree launch, looking
-- 45 degrees up gives the 75 degree max. Tune with playtests.
local CAMERA_PITCH_OFFSET = 30
local AIM_SEND_INTERVAL = 1 / 15
local PREVIEW_DOTS = 40

local currentLauncher: Model? = nil
local aimYaw, aimPitch = 0, 45
local lastSent = 0
local lastSentYaw, lastSentPitch = math.huge, math.huge

-- Preview dots, local only.
local previewFolder = Instance.new("Folder")
previewFolder.Name = "TrajectoryPreview"
previewFolder.Parent = camera
local dots: { Part } = {}
for i = 1, PREVIEW_DOTS do
	local d = Instance.new("Part")
	d.Shape = Enum.PartType.Ball
	d.Size = Vector3.one * 0.5
	d.Material = Enum.Material.Neon
	d.Color = Color3.fromRGB(255, 255, 255)
	d.Anchored = true
	d.CanCollide = false
	d.CanQuery = false
	d.CanTouch = false
	d.CastShadow = false
	d.Transparency = 1
	d.Parent = previewFolder
	dots[i] = d
end

local function hidePreview()
	for _, d in dots do
		d.Transparency = 1
	end
end

local function findLauncher(id: string): Model?
	for _, m in CollectionService:GetTagged(Config.Tags.Launcher) do
		if m:GetAttribute("LauncherId") == id then
			return m :: Model
		end
	end
	return nil
end

local function onLaunchAction(_, state: Enum.UserInputState)
	if not currentLauncher then
		return Enum.ContextActionResult.Pass
	end
	if state == Enum.UserInputState.Begin then
		launchRequest:FireServer("Charge")
	elseif state == Enum.UserInputState.End then
		launchRequest:FireServer("Release", workspace:GetServerTimeNow())
	elseif state == Enum.UserInputState.Cancel then
		launchRequest:FireServer("Cancel")
	end
	return Enum.ContextActionResult.Sink
end

local function onModeAction(_, state: Enum.UserInputState)
	if state == Enum.UserInputState.Begin then
		local mode = if player:GetAttribute("LaunchMode") == "Self" then "Package" else "Self"
		launchRequest:FireServer("Mode", mode)
	end
	return Enum.ContextActionResult.Sink
end

local function onExitAction(_, state: Enum.UserInputState)
	if state == Enum.UserInputState.Begin then
		launchRequest:FireServer("Exit")
	end
	return Enum.ContextActionResult.Sink
end

local function bind()
	ContextActionService:BindAction("FE_Launch", onLaunchAction, false, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2, Enum.KeyCode.Space)
	ContextActionService:BindAction("FE_Mode", onModeAction, false, Enum.KeyCode.F, Enum.KeyCode.ButtonY)
	ContextActionService:BindAction("FE_Exit", onExitAction, false, Enum.KeyCode.X, Enum.KeyCode.ButtonB)
end

local function unbind()
	ContextActionService:UnbindAction("FE_Launch")
	ContextActionService:UnbindAction("FE_Mode")
	ContextActionService:UnbindAction("FE_Exit")
end

local function onOperatingChanged()
	local id = player:GetAttribute("OperatingLauncher")
	if type(id) == "string" and id ~= "" then
		currentLauncher = findLauncher(id)
		if currentLauncher then
			bind()
		end
	else
		currentLauncher = nil
		unbind()
		hidePreview()
	end
end
player:GetAttributeChangedSignal("OperatingLauncher"):Connect(onOperatingChanged)
onOperatingChanged()

local raycastParams = RaycastParams.new()
raycastParams.FilterType = Enum.RaycastFilterType.Exclude

RunService.RenderStepped:Connect(function()
	local launcher = currentLauncher
	if not launcher then
		return
	end
	local base = launcher:FindFirstChild("Base") :: BasePart?
	local barrel = launcher:FindFirstChild("Barrel") :: BasePart?
	if not (base and barrel) then
		return
	end

	-- Camera direction in launcher space -> yaw/pitch.
	local look = base.CFrame:VectorToObjectSpace(camera.CFrame.LookVector)
	local yaw = math.deg(math.atan2(-look.X, -look.Z))
	local pitch = math.deg(math.asin(math.clamp(look.Y, -1, 1))) + CAMERA_PITCH_OFFSET
	-- OnboardingFlow holds the aim on the target for the first shot.
	local lockedYaw, lockedPitch = player:GetAttribute("LockedYaw"), player:GetAttribute("LockedPitch")
	local locked = type(lockedYaw) == "number" and type(lockedPitch) == "number"
	if locked then
		yaw, pitch = lockedYaw, lockedPitch
	end
	aimYaw, aimPitch = LaunchMath.ClampAim(yaw, pitch)

	local now = os.clock()
	if not locked and now - lastSent >= AIM_SEND_INTERVAL and (math.abs(aimYaw - lastSentYaw) > 0.2 or math.abs(aimPitch - lastSentPitch) > 0.2) then
		lastSent = now
		lastSentYaw, lastSentPitch = aimYaw, aimPitch
		aimRemote:FireServer(aimYaw, aimPitch)
	end

	-- Trajectory Preview at the current meter power (full power when idle).
	local pivot = base.CFrame:PointToObjectSpace(barrel.Position)
	local barrelCF = LaunchMath.BarrelCFrame(base.CFrame, pivot, aimYaw, aimPitch)
	local muzzle = LaunchMath.Muzzle(barrelCF, barrel.Size.Z)
	local power = 1
	if player:GetAttribute("Charging") then
		power = LaunchMath.PowerAt(workspace:GetServerTimeNow() - (player:GetAttribute("ChargeStart") or 0))
	end
	local speed = (player:GetAttribute("LaunchMaxSpeed") or 100) * power
	if player:GetAttribute("LaunchMode") == "Self" then
		speed *= Config.Launcher.SelfLaunchSpeedMultiplier
	end
	raycastParams.FilterDescendantsInstances = { launcher, previewFolder, player.Character, workspace:FindFirstChild("Packages") or previewFolder }
	local points, hitIndex = LaunchMath.TraceArc(muzzle.Position, barrelCF.LookVector * speed, raycastParams)
	local total = hitIndex or #points
	local fraction = player:GetAttribute("PreviewFraction") or Config.Launcher.PreviewFraction
	local shown = math.max(2, math.floor(total * fraction))
	for i, d in dots do
		-- Spread the dots evenly over the visible part of the arc.
		local idx = math.floor(1 + (i - 1) * (shown - 1) / (PREVIEW_DOTS - 1))
		local p = points[idx]
		if p then
			d.Position = p
			d.Transparency = 0.15 + 0.6 * (i / PREVIEW_DOTS)
		else
			d.Transparency = 1
		end
	end
end)
