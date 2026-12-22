-- Big moments in the middle of the screen. Each kind has its own entrance:
--   Stamp    slams down at an angle and is gone fast: BONK, FLATTENED, LOOK UP
--   Marquee  a sign with chasing bulbs drops from the top: LUCKY MINUTE
--   Vault    two safe doors shut over the whole screen and open again: REBIRTH
-- A new one replaces the old one.
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Theme)
local Layout = require(script.Parent.Layout)
local Sign = require(script.Parent.Sign)

local Banner = {}
local screen
local current

local function tween(object, seconds, style, direction, goal)
	TweenService:Create(object, TweenInfo.new(seconds, style, direction), goal):Play()
end

local function start(props)
	if not screen then
		screen = Theme.Screen("Banner", 6)
		screen.ScreenInsets = Enum.ScreenInsets.None
	end
	if current then
		current:Destroy()
	end
	props.Parent, props.BackgroundTransparency = screen, 1
	current = Theme.New("Frame", props)
	return current
end

local function finish(frame)
	if current == frame then
		current = nil
	end
	frame:Destroy()
end

function Banner.Stamp(text, color, seconds, subtext)
	local small = Layout.Small
	local frame = start({
		Name = "Stamp", AnchorPoint = Vector2.new(0.5, 0.5), Rotation = -7, Position = UDim2.fromScale(0.5, if small then 0.4 else 0.34),
		Size = if small then UDim2.fromOffset(if subtext then 250 else 180, if subtext then 84 else 66) else UDim2.fromOffset(if subtext then 440 else 320, if subtext then 150 else 116),
	})
	local scale = Theme.New("UIScale", { Parent = frame, Scale = 2.6 })
	-- An ink stamp: a solid slab in the colour with a second line just inside its edge
	local border = if small then 4 else 7
	local slab = Theme.New("Frame", { Name = "Slab", Parent = frame, BackgroundColor3 = color:Lerp(Theme.Ink, 0.12), BorderSizePixel = 0, Size = UDim2.fromScale(1, 1) }, { Theme.Corner(), Theme.Stroke(border, Theme.Ink, true) })
	Theme.New("Frame", { Parent = slab, BackgroundTransparency = 1, Position = UDim2.fromOffset(border, border), Size = UDim2.new(1, -border * 2, 1, -border * 2) }, { Theme.Corner(2), Theme.Stroke(2, Theme.White, true) })
	Theme.Label({ Parent = slab, Text = text, Position = UDim2.fromScale(0.05, 0.08), Size = UDim2.fromScale(0.9, if subtext then 0.62 else 0.84) })
	if subtext then
		Theme.Text({ Parent = slab, Text = subtext, TextColor3 = Theme.Ink, TextSize = if small then 15 else 26, TextXAlignment = Enum.TextXAlignment.Center, Position = UDim2.fromScale(0, 0.7), Size = UDim2.fromScale(1, 0.2) })
	end
	tween(scale, 0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Scale = 1 })
	task.delay(seconds, finish, frame)
end

function Banner.Marquee(text, seconds, subtext)
	local small = Layout.Small
	local width, height = if small then 300 else 520, if small then 92 else 150
	local rest = UDim2.new(0.5, 0, 0, if small then 54 else 130)
	local frame = start({ Name = "Marquee", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, -height - 60), Size = UDim2.fromOffset(width, height) })
	-- The two poles it hangs from
	for _, x in { 0.12, 0.88 } do
		Theme.New("Frame", { Parent = frame, BorderSizePixel = 0, BackgroundColor3 = Theme.SteelLight, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(x, 0), Size = UDim2.fromOffset(6, 400) })
	end
	local board = Sign.Board({ Parent = frame, Size = UDim2.fromScale(1, 1) }, if small then 4 else 6)
	local bulb = if small then 8 else 12
	local chase = {
		Sign.Bulbs({ Parent = board, Size = UDim2.new(1, 0, 0, bulb * 2) }, 14, bulb),
		Sign.Bulbs({ Parent = board, AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, bulb * 2) }, 14, bulb),
	}
	Theme.Text({ Parent = board, FontFace = Theme.Font, Text = text, TextColor3 = Theme.Gold, TextSize = if small then 42 else 80, TextXAlignment = Enum.TextXAlignment.Center, Position = UDim2.fromScale(0, 0.17), Size = UDim2.fromScale(1, 0.42) })
	Theme.Text({ Parent = board, Text = subtext or "", TextSize = if small then 16 else 25, TextXAlignment = Enum.TextXAlignment.Center, Position = UDim2.fromScale(0, 0.6), Size = UDim2.fromScale(1, 0.2) })
	tween(frame, 0.55, Enum.EasingStyle.Bounce, Enum.EasingDirection.Out, { Position = rest })
	task.spawn(function()
		local stop = os.clock() + seconds
		while os.clock() < stop and frame.Parent do
			for _, step in chase do
				step()
			end
			task.wait(0.16)
		end
		if frame.Parent then
			tween(frame, 0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Position = UDim2.new(0.5, 0, 0, -height - 60) })
			task.wait(0.3)
			finish(frame)
		end
	end)
end

function Banner.Vault(text, seconds, subtext)
	local small = Layout.Small
	local frame = start({ Name = "Vault", Size = UDim2.fromScale(1, 1), ClipsDescendants = true })
	local doors = {}
	local tape = 28
	local tiles = math.max(1, math.round(frame.AbsoluteSize.Y / tape))
	for _, side in { -1, 1 } do
		local open, shut = if side < 0 then -0.52 else 1.02, if side < 0 then 0 else 0.5
		local door = Theme.New("Frame", { Name = "Door", Parent = frame, BorderSizePixel = 0, BackgroundColor3 = Theme.Steel, Position = UDim2.fromScale(open, 0), Size = UDim2.fromScale(0.5, 1) })
		Theme.New("Frame", { Parent = door, BackgroundTransparency = 1, Position = UDim2.fromScale(0.06, 0.06), Size = UDim2.fromScale(0.88, 0.88) }, { Theme.Corner(), Theme.Stroke(5, Theme.SteelLight, true) })
		Sign.Hazard({ Parent = door, AnchorPoint = Vector2.new(if side < 0 then 1 else 0, 0), Position = UDim2.fromScale(if side < 0 then 1 else 0, 0), Size = UDim2.new(0, tape, 1, 0) }, 1, tiles)
		doors[door] = { Open = open, Shut = shut }
	end
	for door, place in doors do
		tween(door, 0.35, Enum.EasingStyle.Bounce, Enum.EasingDirection.Out, { Position = UDim2.fromScale(place.Shut, 0) })
	end
	task.spawn(function()
		task.wait(0.35)
		if not frame.Parent then
			return
		end
		local plate = Sign.Board({ Parent = frame, ZIndex = 3, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = if small then UDim2.fromOffset(280, 100) else UDim2.fromOffset(460, 160) }, 5)
		local _, wheel = Sign.Dial({ Name = "Dial", Parent = plate, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, if small then -10 else -30), Size = if small then UDim2.fromOffset(96, 96) else UDim2.fromOffset(200, 200) })
		tween(wheel, seconds, Enum.EasingStyle.Quint, Enum.EasingDirection.InOut, { Rotation = 540 })
		Theme.Text({ Parent = plate, FontFace = Theme.Font, Text = text, TextColor3 = Theme.Gold, TextSize = if small then 54 else 100, TextXAlignment = Enum.TextXAlignment.Center, Position = UDim2.fromScale(0, 0.08), Size = UDim2.fromScale(1, 0.56) })
		Theme.Text({ Parent = plate, Text = subtext or "", TextSize = if small then 17 else 27, TextXAlignment = Enum.TextXAlignment.Center, Position = UDim2.fromScale(0, 0.66), Size = UDim2.fromScale(1, 0.22) })
		task.wait(seconds)
		if not frame.Parent then
			return
		end
		plate:Destroy()
		for door, place in doors do
			tween(door, 0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Position = UDim2.fromScale(place.Open, 0) })
		end
		task.wait(0.45)
		finish(frame)
	end)
end

return Banner
