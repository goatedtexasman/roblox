-- One big line of text that pops in the middle of the screen: FLATTENED!, LUCKY MINUTE!, REBIRTH!
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Theme)
local Layout = require(script.Parent.Layout)

local Banner = {}
local screen
local current

function Banner.Show(text, color, seconds, subtext)
	screen = screen or Theme.Screen("Banner", 4)
	if current then
		current:Destroy()
	end
	local small = Layout.Small
	local frame = Theme.New("Frame", {
		Name = "Banner", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Rotation = -4,
		Position = UDim2.fromScale(0.5, if small then 0.38 else 0.3), Size = if small then UDim2.fromOffset(330, 84) else UDim2.fromOffset(620, 140),
	})
	current = frame
	local scale = Theme.New("UIScale", { Parent = frame, Scale = 0.2 })
	Theme.Label({ Parent = frame, Text = text, TextColor3 = color, Size = UDim2.fromScale(1, if subtext then 0.68 else 1) })
	if subtext then
		Theme.Label({ Parent = frame, Text = subtext, Position = UDim2.fromScale(0, 0.7), Size = UDim2.fromScale(1, 0.3) })
	end
	TweenService:Create(scale, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Scale = 1 }):Play()
	TweenService:Create(frame, TweenInfo.new(0.5, Enum.EasingStyle.Elastic), { Rotation = 0 }):Play()
	task.delay(seconds, function()
		if current == frame then
			current = nil
			TweenService:Create(scale, TweenInfo.new(0.2), { Scale = 0 }):Play()
			task.wait(0.2)
			frame:Destroy()
		end
	end)
end

return Banner
