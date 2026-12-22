-- Camera shake, downward punch and field-of-view kick. All fade out by themselves.
-- Only moves and rolls the camera: turning it would leak into the player's own aim, because
-- Roblox's camera script reads its look direction back every frame.
local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")

local CameraFx = {}
local shake, punch, kick = 0, 0, 0
local baseFov

function CameraFx.Shake(amount)
	shake = math.max(shake, math.min(amount, 2))
end

function CameraFx.Punch(studs)
	punch = math.max(punch, math.min(studs, 3))
end

-- Positive widens the view
function CameraFx.Fov(degrees)
	kick = math.clamp(degrees, -15, 20)
end

local function step(dt)
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	if GuiService.ReducedMotionEnabled then
		shake, punch, kick = 0, 0, 0
	end
	if shake > 0.01 or punch > 0.01 then
		local t = os.clock() * 16
		camera.CFrame *= CFrame.new(math.noise(t, 1) * 2 * shake, math.noise(t, 7) * 2 * shake - punch, 0)
			* CFrame.Angles(0, 0, math.noise(t, 13) * 0.06 * shake)
		shake *= math.exp(-5 * dt)
		punch *= math.exp(-9 * dt)
	end
	if math.abs(kick) > 0.05 then
		baseFov = baseFov or camera.FieldOfView
		camera.FieldOfView = baseFov + kick
		kick *= math.exp(-6 * dt)
	elseif baseFov then
		camera.FieldOfView = baseFov
		baseFov = nil
	end
end

-- After the camera script, so the offset is not overwritten
RunService:BindToRenderStep("DropASafeCamera", Enum.RenderPriority.Camera.Value + 1, step)

return CameraFx
