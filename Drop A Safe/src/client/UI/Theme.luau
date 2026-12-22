-- Shared look and small builders for all UI. Signs, bulbs and hazard tape are in Sign.
local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")
local Fonts = require(game:GetService("ReplicatedStorage").Shared.Util.Fonts)

local Theme = {
	Font = Fonts.Title,
	Body = Fonts.Body,
	Ink = Color3.fromRGB(24, 26, 42), -- outlines, and text on light buttons
	Board = Color3.fromRGB(40, 45, 75), -- the navy of the signs on the map
	Inset = Color3.fromRGB(29, 32, 56), -- rows and slots cut into a board
	Steel = Color3.fromRGB(62, 67, 82),
	SteelLight = Color3.fromRGB(128, 135, 152),
	White = Color3.new(1, 1, 1),
	Muted = Color3.fromRGB(178, 184, 210),
	Green = Color3.fromRGB(85, 215, 95),
	Red = Color3.fromRGB(255, 85, 85),
	Gold = Color3.fromRGB(255, 205, 60),
	Off = Color3.fromRGB(74, 79, 108), -- buttons that can't be used yet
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
	return Theme.New("UICorner", { CornerRadius = UDim.new(0, radius or 4) })
end

function Theme.Stroke(thickness, color, border)
	return Theme.New("UIStroke", {
		Thickness = thickness or 3, Color = color or Theme.Ink,
		ApplyStrokeMode = if border then Enum.ApplyStrokeMode.Border else Enum.ApplyStrokeMode.Contextual,
	})
end

local function text(props, defaults)
	for key, value in props do
		defaults[key] = value
	end
	return defaults
end

-- Big outlined words with nothing behind them. They stretch to fill their box.
function Theme.Label(props)
	return Theme.New("TextLabel", text(props, { BackgroundTransparency = 1, FontFace = Theme.Font, TextColor3 = Theme.White, TextScaled = true, Text = "" }), { Theme.Stroke(2.5) })
end

-- Plain text for boards and plates. Give it a TextSize.
function Theme.Text(props)
	return Theme.New("TextLabel", text(props, { BackgroundTransparency = 1, FontFace = Theme.Body, TextColor3 = Theme.White, TextSize = 16, Text = "", TextXAlignment = Enum.TextXAlignment.Left }))
end

-- Square-cornered button with a thick lower edge
function Theme.Button(props)
	return Theme.New("TextButton", text(props, { FontFace = Theme.Font, TextColor3 = Theme.Ink, TextSize = 24, BackgroundColor3 = Theme.Green, BorderSizePixel = 0, AutoButtonColor = true }), {
		Theme.Corner(),
		Theme.New("Frame", {
			Name = "Edge", BackgroundColor3 = Color3.new(), BackgroundTransparency = 0.65, BorderSizePixel = 0,
			AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, 5),
		}, { Theme.Corner() }),
	})
end

-- The key or gamepad button that does the same thing, drawn as a key cap
function Theme.KeyCap(props)
	return Theme.New("TextLabel", text(props, { Name = "Key", FontFace = Theme.Font, TextColor3 = Theme.Ink, TextSize = 18, BackgroundColor3 = Color3.fromRGB(240, 236, 220), BorderSizePixel = 0 }), {
		Theme.Corner(), Theme.Stroke(2, Theme.Ink, true),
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
