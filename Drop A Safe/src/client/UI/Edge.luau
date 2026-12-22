-- A coloured glow around the edge of the screen. Edge.New(name, color) returns an object with
-- SetStrength(0 to 1) and Flash(seconds).
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Theme)

local Edge = {}
Edge.__index = Edge

-- anchor/position, size, gradient rotation (solid at the screen edge, clear towards the middle)
local SIDES = {
	{ Vector2.new(0, 0), UDim2.fromScale(0, 0), UDim2.fromScale(1, 0.2), 90 },
	{ Vector2.new(0, 1), UDim2.fromScale(0, 1), UDim2.fromScale(1, 0.2), -90 },
	{ Vector2.new(0, 0), UDim2.fromScale(0, 0), UDim2.fromScale(0.13, 1), 0 },
	{ Vector2.new(1, 0), UDim2.fromScale(1, 0), UDim2.fromScale(0.13, 1), 180 },
}

function Edge.New(name, color)
	local screen = Theme.Screen(name, -1)
	screen.ScreenInsets = Enum.ScreenInsets.None
	screen.Enabled = false
	local self = setmetatable({ Screen = screen, Frames = {}, Token = 0 }, Edge)
	for _, side in SIDES do
		table.insert(self.Frames, Theme.New("Frame", {
			Parent = screen, BorderSizePixel = 0, BackgroundColor3 = color, BackgroundTransparency = 1,
			AnchorPoint = side[1], Position = side[2], Size = side[3],
		}, { Theme.New("UIGradient", { Rotation = side[4], Transparency = NumberSequence.new(0, 1) }) }))
	end
	return self
end

function Edge:SetColor(color)
	for _, frame in self.Frames do
		frame.BackgroundColor3 = color
	end
end

function Edge:SetStrength(strength)
	self.Token += 1
	self.Screen.Enabled = strength > 0.01
	for _, frame in self.Frames do
		frame.BackgroundTransparency = 1 - strength
	end
end

function Edge:Flash(seconds, strength)
	self:SetStrength(strength or 0.8)
	local token = self.Token
	for _, frame in self.Frames do
		TweenService:Create(frame, TweenInfo.new(seconds), { BackgroundTransparency = 1 }):Play()
	end
	task.delay(seconds, function()
		if self.Token == token then
			self.Screen.Enabled = false
		end
	end)
end

return Edge
