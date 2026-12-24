-- Cash, haul, the way home, the stick and the two buttons
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local Hud = { stick = Vector2.zero, holding = false }

local gui = Instance.new("ScreenGui")
gui.Name = "Hud"
gui.ResetOnSpawn = false
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

local function make(class, props, parent)
	local made = Instance.new(class)
	for key, value in props do
		made[key] = value
	end
	made.Parent = parent or gui
	return made
end

local function round(target, scale)
	make("UICorner", { CornerRadius = UDim.new(scale, 0) }, target)
end

local function text(position, size, anchor)
	local label = make("TextLabel", {
		Position = position, Size = size, AnchorPoint = anchor,
		BackgroundTransparency = 1, Font = Enum.Font.GothamBold, TextScaled = true,
		TextColor3 = Color3.new(1, 1, 1), Text = "",
	})
	make("UIStroke", { Thickness = 2 }, label)
	return label
end

local mid = Vector2.new(0.5, 0)
Hud.haul = text(UDim2.new(0.5, 0, 0, 8), UDim2.new(0.6, 0, 0, 30), mid)
Hud.home = text(UDim2.new(0.5, 0, 0, 40), UDim2.new(0.5, 0, 0, 22), mid)
Hud.note = text(UDim2.new(0.5, 0, 0.25, 0), UDim2.new(0.7, 0, 0, 34), mid)

local function button(label, position, color)
	local made = make("TextButton", {
		Position = position, Size = UDim2.fromOffset(92, 92), AnchorPoint = Vector2.new(1, 1),
		BackgroundColor3 = color, Font = Enum.Font.GothamBlack, TextSize = 22,
		TextColor3 = Color3.new(1, 1, 1), Text = label,
	})
	round(made, 0.5)
	return made
end
Hud.grab = button("GRAB", UDim2.new(1, -24, 1, -24), Color3.fromRGB(50, 130, 230))
Hud.drop = button("DROP", UDim2.new(1, -128, 1, -60), Color3.fromRGB(220, 70, 60))

Hud.land = button("LAND", UDim2.new(1, -24, 1, -128), Color3.fromRGB(60, 170, 80))
Hud.land.Visible = false

Hud.grab.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
		Hud.holding = true
		input.Changed:Connect(function()
			if input.UserInputState == Enum.UserInputState.End then
				Hud.holding = false
			end
		end)
	end
end)

local stickBase

-- Flight controls go away while you walk
function Hud.flying(on)
	Hud.grab.Visible = on
	Hud.drop.Visible = on
	Hud.haul.Visible = on
	Hud.home.Visible = on
	if stickBase then
		stickBase.Visible = on
	end
	if not on then
		Hud.holding = false
		Hud.stick = Vector2.zero
		Hud.land.Visible = false
	end
end

-- A thumb stick for touch screens
if UserInputService.TouchEnabled then
	local base = make("Frame", {
		Position = UDim2.new(0, 36, 1, -36), Size = UDim2.fromOffset(120, 120), AnchorPoint = Vector2.new(0, 1),
		BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.6, Active = true,
	})
	stickBase = base
	round(base, 0.5)
	local knob = make("Frame", {
		Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(50, 50), AnchorPoint = Vector2.new(0.5, 0.5),
		BackgroundColor3 = Color3.new(1, 1, 1),
	}, base)
	round(knob, 0.5)
	local finger
	local function move(position)
		local delta = Vector2.new(position.X, position.Y) - (base.AbsolutePosition + base.AbsoluteSize / 2)
		if delta.Magnitude > 50 then
			delta = delta.Unit * 50
		end
		knob.Position = UDim2.new(0.5, delta.X, 0.5, delta.Y)
		Hud.stick = delta / 50
	end
	base.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch and not finger then
			finger = input
			move(input.Position)
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if input == finger then
			move(input.Position)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input == finger then
			finger = nil
			knob.Position = UDim2.fromScale(0.5, 0.5)
			Hud.stick = Vector2.zero
		end
	end)
end

local noteNumber = 0
function Hud.say(message, seconds)
	noteNumber += 1
	local number = noteNumber
	Hud.note.Text = message
	task.delay(seconds or 2.5, function()
		if number == noteNumber then
			Hud.note.Text = ""
		end
	end)
end

return Hud
