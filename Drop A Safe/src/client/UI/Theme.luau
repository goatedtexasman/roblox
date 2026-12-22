-- Shared look and small builders for all UI.
local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")

local Theme = {
	Font = Enum.Font.FredokaOne,
	Dark = Color3.fromRGB(28, 30, 44),
	Panel = Color3.fromRGB(45, 49, 72),
	White = Color3.new(1, 1, 1),
	Green = Color3.fromRGB(85, 215, 95),
	Red = Color3.fromRGB(255, 85, 85),
	Gold = Color3.fromRGB(255, 205, 60),
	Blue = Color3.fromRGB(70, 175, 255),
	Grey = Color3.fromRGB(120, 125, 145),
}

function Theme.New(class, props, children)
	local instance = Instance.new(class)
	for key, value in props do
		if key ~= "Parent" then
			instance[key] = value
		end
	end
	for _, child in children or {} do
		child.Parent = instance
	end
	instance.Parent = props.Parent
	return instance
end

function Theme.Corner(radius)
	return Theme.New("UICorner", { CornerRadius = UDim.new(0, radius or 14) })
end

function Theme.Stroke(thickness, color, border)
	return Theme.New("UIStroke", {
		Thickness = thickness or 3, Color = color or Theme.Dark,
		ApplyStrokeMode = if border then Enum.ApplyStrokeMode.Border else Enum.ApplyStrokeMode.Contextual,
	})
end

function Theme.Label(props)
	local defaults = { BackgroundTransparency = 1, Font = Theme.Font, TextColor3 = Theme.White, TextScaled = true, Text = "" }
	for key, value in props do
		defaults[key] = value
	end
	return Theme.New("TextLabel", defaults, { Theme.Stroke(2.5) })
end

function Theme.Button(props)
	local defaults = { Font = Theme.Font, TextColor3 = Theme.White, TextScaled = true, BackgroundColor3 = Theme.Green, AutoButtonColor = true }
	for key, value in props do
		defaults[key] = value
	end
	return Theme.New("TextButton", defaults, {
		Theme.Corner(), Theme.Stroke(3, Theme.Dark, true), Theme.Stroke(2.5),
		Theme.New("UIPadding", { PaddingTop = UDim.new(0.14, 0), PaddingBottom = UDim.new(0.14, 0), PaddingLeft = UDim.new(0.06, 0), PaddingRight = UDim.new(0.06, 0) }),
	})
end

-- Fades out a label made with Theme.Label, stroke included, then removes it
function Theme.FadeAway(label, seconds)
	local fade = TweenInfo.new(seconds)
	TweenService:Create(label, fade, { TextTransparency = 1 }):Play()
	for _, child in label:GetChildren() do
		if child:IsA("UIStroke") then
			TweenService:Create(child, fade, { Transparency = 1 }):Play()
		end
	end
	Debris:AddItem(label, seconds)
end

function Theme.Screen(name, order)
	return Theme.New("ScreenGui", {
		Name = name, ResetOnSpawn = false, DisplayOrder = order or 0, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui"),
	})
end

return Theme
