--[[
	LaunchMath (ReplicatedStorage.Shared.LaunchMath)
	Pure functions shared by server and client, so the power meter and the
	trajectory preview the UI draws match exactly what the server fires.
]]

local Config = require(script.Parent.Config)

local LaunchMath = {}

-- Power 0..1 for a charge that has run `elapsed` seconds. Fills over
-- MeterFillTime, then bounces back down, and so on.
-- UI: elapsed = workspace:GetServerTimeNow() - player:GetAttribute("ChargeStart")
function LaunchMath.PowerAt(elapsed: number): number
	local t = math.max(elapsed, 0) / Config.Launcher.MeterFillTime
	local phase = t % 2
	local raw = if phase <= 1 then phase else 2 - phase
	return math.max(raw, Config.Launcher.MinPower)
end

-- Full-power launch speed for a launcher tier with a Power upgrade multiplier.
-- Flat-ground range at 45 degrees is v^2 / g, so v = sqrt(range * g).
function LaunchMath.MaxSpeed(tier: string, rangeMultiplier: number): number
	local def = Config.LauncherTiers[tier] or Config.LauncherTiers.Slingshot
	return math.sqrt(def.Range * rangeMultiplier * workspace.Gravity)
end

function LaunchMath.ClampAim(yaw: number, pitch: number): (number, number)
	local l = Config.Launcher
	return math.clamp(yaw, -l.YawLimit, l.YawLimit), math.clamp(pitch, l.PitchMin, l.PitchMax)
end

-- Barrel CFrame for a launcher base CFrame and aim in degrees. The barrel
-- points along its LookVector (-Z) and turns around `pivotOffset` (base space).
function LaunchMath.BarrelCFrame(baseCFrame: CFrame, pivotOffset: Vector3, yaw: number, pitch: number): CFrame
	return baseCFrame * CFrame.new(pivotOffset) * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.Angles(math.rad(pitch), 0, 0)
end

-- Muzzle point: front face of the barrel.
function LaunchMath.Muzzle(barrelCFrame: CFrame, barrelLength: number): CFrame
	return barrelCFrame * CFrame.new(0, 0, -barrelLength / 2 - 1.5)
end

-- Ballistic arc points (no drag) until it hits something or maxTime passes.
-- Returns points and the index where it hit (or nil). The preview shows the
-- first `fraction` of the points.
function LaunchMath.TraceArc(origin: Vector3, velocity: Vector3, params: RaycastParams?, dt: number?, maxTime: number?): ({ Vector3 }, number?)
	local step = dt or 1 / 30
	local limit = maxTime or 8
	local g = Vector3.new(0, -workspace.Gravity, 0)
	local points = { origin }
	local last = origin
	local t = 0
	while t < limit do
		t += step
		local p = origin + velocity * t + 0.5 * g * t * t
		local hit = workspace:Raycast(last, p - last, params)
		if hit then
			table.insert(points, hit.Position)
			return points, #points
		end
		table.insert(points, p)
		last = p
	end
	return points, nil
end

return LaunchMath
