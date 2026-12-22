-- Draws every ProximityPrompt as a small sign: the key, what it does, and a gold bar that fills
-- while you hold. Tapping or clicking the sign works too. Which prompts show is up to PromptController.
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Parent.UI.Theme)
local Sign = require(script.Parent.Parent.UI.Sign)

local PromptSignController = {}
local WIDTH, HEIGHT = 320, 60
local screen
local signs = {} -- [prompt] = function that takes the sign down

local function capText(prompt, inputType)
	if inputType == Enum.ProximityPromptInputType.Touch then
		return "TAP"
	elseif inputType == Enum.ProximityPromptInputType.Gamepad then
		return (prompt.GamepadKeyCode.Name:gsub("^Button", ""))
	end
	return prompt.KeyboardKeyCode.Name
end

local function worldPosition(prompt)
	local parent = prompt.Parent
	if not parent then
		return nil
	elseif parent:IsA("Attachment") then
		return parent.WorldPosition
	end
	return if parent:IsA("PVInstance") then parent:GetPivot().Position else nil
end

-- Follows the thing in the world, and stays on screen when that is only just out of view
local function place(prompt, gui)
	local camera, position = workspace.CurrentCamera, worldPosition(prompt)
	local point = camera and position and camera:WorldToViewportPoint(position)
	gui.Visible = point ~= nil and point.Z > 0
	if gui.Visible then
		local view = camera.ViewportSize
		gui.Position = UDim2.fromOffset(
			math.clamp(point.X + prompt.UIOffset.X, WIDTH / 2, math.max(WIDTH / 2, view.X - WIDTH / 2)),
			math.clamp(point.Y - prompt.UIOffset.Y, HEIGHT / 2, math.max(HEIGHT / 2, view.Y - HEIGHT / 2))
		)
	end
end

local function show(prompt, inputType)
	if signs[prompt] then
		signs[prompt]()
	end
	local gui = Theme.New("Frame", { Name = "PromptSign", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(WIDTH, HEIGHT) })
	place(prompt, gui)
	local board = Sign.Board({ Name = "Board", Parent = gui, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(0, 50), AutomaticSize = Enum.AutomaticSize.X, ClipsDescendants = true }, 2.5)
	local cap = capText(prompt, inputType)
	local capWidth = if #cap > 1 then 40 else 30
	Theme.KeyCap({ Parent = board, Text = cap, TextSize = if #cap > 1 then 18 else 22, Position = UDim2.fromOffset(9, 8), Size = UDim2.fromOffset(capWidth, 30) })
	local function line(name, y, height, props)
		props.Name, props.Parent, props.AutomaticSize = name, board, Enum.AutomaticSize.X
		props.Position, props.Size = UDim2.fromOffset(capWidth + 19, y), UDim2.fromOffset(0, height)
		local label = Theme.Text(props)
		Theme.New("UIPadding", { Parent = label, PaddingRight = UDim.new(0, 14) })
		return label
	end
	local action = line("Action", 3, 26, { FontFace = Theme.Font, TextSize = 24 })
	local object = line("Object", 27, 15, { TextSize = 14, TextColor3 = Theme.Muted })
	local bar = Theme.New("Frame", { Name = "Hold", Parent = gui, BorderSizePixel = 0, BackgroundColor3 = Theme.Gold, ZIndex = 2 })
	local function layout()
		action.Text, object.Text = string.upper(prompt.ActionText), prompt.ObjectText
	end
	layout()

	local filling
	local function fill(on)
		if filling then
			filling:Cancel()
		end
		-- Sits along the bottom of the board, whatever width the words made it
		local width = board.AbsoluteSize.X
		bar.Position = UDim2.new(0.5, -width / 2, 0.5, 19)
		bar.Size = UDim2.fromOffset(0, 6)
		if on and prompt.HoldDuration > 0 then
			filling = TweenService:Create(bar, TweenInfo.new(prompt.HoldDuration, Enum.EasingStyle.Linear), { Size = UDim2.fromOffset(width, 6) })
			filling:Play()
		end
	end
	fill(false)

	-- Exactly as big as the board, so it never swallows a click or a camera drag beside it
	local button = Theme.New("TextButton", { Name = "Press", Parent = gui, Text = "", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), ZIndex = 3 })
	local function fit()
		button.Size = UDim2.fromOffset(board.AbsoluteSize.X, board.AbsoluteSize.Y)
	end
	board:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()
	local held = false
	local function release()
		if held then
			held = false
			prompt:InputHoldEnd()
		end
	end
	button.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			held = true
			prompt:InputHoldBegin()
		end
	end)
	button.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			release()
		end
	end)

	local connections = {
		prompt.PromptButtonHoldBegan:Connect(function() fill(true) end),
		prompt.PromptButtonHoldEnded:Connect(function() fill(false) end),
		prompt:GetPropertyChangedSignal("ActionText"):Connect(layout),
		prompt:GetPropertyChangedSignal("ObjectText"):Connect(layout),
	}
	local following = RunService.RenderStepped:Connect(function()
		place(prompt, gui)
	end)
	table.insert(connections, following)
	signs[prompt] = function()
		signs[prompt] = nil
		release()
		for _, connection in connections do
			connection:Disconnect()
		end
		gui:Destroy()
	end
end

function PromptSignController.Start()
	screen = Theme.Screen("Prompts", 0)
	screen.ScreenInsets = Enum.ScreenInsets.None -- so its corner is the camera's corner
	local function restyle(instance)
		if instance:IsA("ProximityPrompt") then
			instance.Style = Enum.ProximityPromptStyle.Custom
		end
	end
	ProximityPromptService.PromptShown:Connect(show)
	ProximityPromptService.PromptHidden:Connect(function(prompt)
		if signs[prompt] then
			signs[prompt]()
		end
	end)
	workspace.DescendantAdded:Connect(restyle)
	for _, instance in workspace:GetDescendants() do
		restyle(instance)
	end
end

return PromptSignController
