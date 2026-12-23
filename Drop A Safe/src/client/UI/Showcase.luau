-- A picture of a real game model inside a menu, slowly turning.
--   local picture = Showcase.New({ Parent = row, Size = ... })
--   Showcase.Set(picture, Models.Loot(item))
--   Showcase.Set(picture, model, 0.25)   turns only this far (radians) and fills the picture. For words.
--   A fourth argument, a Vector3, frames that size instead, so several pictures share one scale.
local RunService = game:GetService("RunService")
local Theme = require(script.Parent.Theme)

local Showcase = {}
local FOV = 30
local shown = {} -- [ViewportFrame] = { Center, Distance, Size, Swing }

function Showcase.New(props)
	local defaults = {
		BackgroundTransparency = 1, Ambient = Color3.fromRGB(165, 165, 180), LightColor = Color3.fromRGB(255, 250, 235), LightDirection = Vector3.new(-1, -1.5, 1),
	}
	for key, value in props do
		defaults[key] = value
	end
	local view = Theme.New("ViewportFrame", defaults)
	view.CurrentCamera = Theme.New("Camera", { Parent = view, FieldOfView = FOV })
	view.Destroying:Connect(function()
		shown[view] = nil
	end)
	return view
end

function Showcase.Set(view, model, swing, frameSize)
	local old = view:FindFirstChildOfClass("Model")
	if old then
		old:Destroy()
	end
	model:PivotTo(CFrame.new())
	model.Parent = view
	local box, size = model:GetBoundingBox()
	shown[view] = { Center = box.Position, Size = frameSize or size, Swing = swing, Distance = size.Magnitude / 2 / math.sin(math.rad(FOV / 2)) * 0.92 }
end

local function visible(view)
	local object = view
	while object and object:IsA("GuiObject") do
		if not object.Visible then
			return false
		end
		object = object.Parent
	end
	return object ~= nil
end

RunService.RenderStepped:Connect(function()
	local turn = os.clock() * 0.8
	for view, state in shown do
		if visible(view) then
			local distance, tilt = state.Distance, -18
			if state.Swing then
				local frame, half = view.AbsoluteSize, math.tan(math.rad(FOV / 2))
				tilt = -8
				distance = math.max(state.Size.Y / 2 / half, state.Size.X / 2 / half * frame.Y / math.max(frame.X, 1)) * 1.08 + state.Size.Z / 2
			end
			-- Models face -Z, so start in front of them
			local from = CFrame.Angles(0, math.pi + math.sin(turn) * (state.Swing or 0.7), 0) * CFrame.Angles(math.rad(tilt), 0, 0)
			view.CurrentCamera.CFrame = CFrame.new(state.Center) * from * CFrame.new(0, 0, distance)
		end
	end
end)

return Showcase
