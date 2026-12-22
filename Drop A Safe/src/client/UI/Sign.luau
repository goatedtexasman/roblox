-- Pieces that make the menus look like the signs on the map: gold-framed boards, marquee bulbs,
-- the yard's striped awning and hazard tape.
local Theme = require(script.Parent.Theme)

local Sign = {}
local CREAM = Color3.fromRGB(255, 245, 190)
local PINK = Color3.fromRGB(255, 120, 120)
local AWNING_RED = Color3.fromRGB(240, 65, 75)
local AWNING_WHITE = Color3.fromRGB(250, 250, 250)
local YELLOW = Color3.fromRGB(255, 200, 40)
local BLACK = Color3.fromRGB(35, 35, 45)

-- Navy board with a gold frame. thickness is the frame's.
function Sign.Board(props, thickness)
	local defaults = { BackgroundColor3 = Theme.Board, BorderSizePixel = 0 }
	for key, value in props do
		defaults[key] = value
	end
	return Theme.New("Frame", defaults, { Theme.Corner(4), Theme.Stroke(thickness or 3, Theme.Gold, true) })
end

-- A row of light bulbs across the middle of a strip. Returns a function that lights every second
-- one, so calling it over and over makes them chase.
function Sign.Bulbs(props, count, size)
	local strip = Theme.New("Frame", props)
	strip.BackgroundTransparency = 1
	local bulbs = {}
	for i = 1, count do
		bulbs[i] = Theme.New("Frame", {
			Name = "Bulb", Parent = strip, BorderSizePixel = 0, BackgroundColor3 = if i % 2 == 0 then PINK else CREAM, ZIndex = strip.ZIndex,
			AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale((i - 0.5) / count, 0.5), Size = UDim2.fromOffset(size, size),
		}, { Theme.Corner(size) })
	end
	local step = 0
	return function()
		step += 1
		for i, bulb in bulbs do
			bulb.BackgroundTransparency = if (i + step) % 2 == 0 then 0 else 0.65
		end
	end
end

-- Red and white stripes with a scalloped lower edge
function Sign.Awning(props, panels)
	local strip = Theme.New("Frame", props)
	strip.BackgroundTransparency = 1
	for i = 1, panels do
		local color = if i % 2 == 1 then AWNING_RED else AWNING_WHITE
		local place, width = (i - 1) / panels, 1 / panels
		Theme.New("Frame", { Parent = strip, BorderSizePixel = 0, BackgroundColor3 = color, Position = UDim2.fromScale(place, 0), Size = UDim2.fromScale(width, 0.7) })
		Theme.New("Frame", { Parent = strip, BorderSizePixel = 0, BackgroundColor3 = color, Position = UDim2.fromScale(place, 0.3), Size = UDim2.fromScale(width, 0.7) }, {
			Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }),
		})
	end
	return strip
end

-- Yellow and black tape, made of square tiles whose stripes line up with their neighbours
function Sign.Hazard(props, columns, rows)
	local tape = Theme.New("Frame", props)
	tape.BackgroundTransparency = 1
	local stripes = ColorSequence.new({
		ColorSequenceKeypoint.new(0, YELLOW), ColorSequenceKeypoint.new(0.249, YELLOW),
		ColorSequenceKeypoint.new(0.25, BLACK), ColorSequenceKeypoint.new(0.499, BLACK),
		ColorSequenceKeypoint.new(0.5, YELLOW), ColorSequenceKeypoint.new(0.749, YELLOW),
		ColorSequenceKeypoint.new(0.75, BLACK), ColorSequenceKeypoint.new(1, BLACK),
	})
	for column = 0, columns - 1 do
		for row = 0, (rows or 1) - 1 do
			Theme.New("Frame", {
				Parent = tape, BorderSizePixel = 0, BackgroundColor3 = Theme.White, ZIndex = tape.ZIndex,
				Position = UDim2.fromScale(column / columns, row / (rows or 1)), Size = UDim2.fromScale(1 / columns, 1 / (rows or 1)),
			}, { Theme.New("UIGradient", { Color = stripes, Rotation = 45 }) })
		end
	end
	return tape
end

-- The combination dial off a safe door. Returns the dial and the part of it to rotate.
function Sign.Dial(props)
	local dial = Theme.New("Frame", props, { Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }), Theme.Stroke(2, Theme.Ink, true) })
	dial.BackgroundColor3, dial.BorderSizePixel = Theme.SteelLight, 0
	local wheel = Theme.New("Frame", { Name = "Wheel", Parent = dial, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1) })
	local function bar(rotation, width, length, color)
		Theme.New("Frame", {
			Parent = wheel, BorderSizePixel = 0, BackgroundColor3 = color, AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(width, length), Rotation = rotation,
		})
	end
	for i = 0, 5 do
		bar(i * 30, 0.05, 0.92, Theme.Ink)
	end
	-- Covers the middle of the bars, which leaves tick marks around the rim
	Theme.New("Frame", {
		Parent = wheel, BorderSizePixel = 0, BackgroundColor3 = Theme.Steel, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.68, 0.68),
	}, { Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
	Theme.New("Frame", {
		Parent = wheel, BorderSizePixel = 0, BackgroundColor3 = Theme.Gold, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.18), Size = UDim2.fromScale(0.1, 0.34),
	})
	return dial, wheel
end

return Sign
