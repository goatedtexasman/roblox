-- What is on screen during the drop cutscene: two black film bars, a skip button, and once the safe
-- lands a sign whose dial clicks round as the rarity changes.
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Theme)
local Layout = require(script.Parent.Layout)
local Sign = require(script.Parent.Sign)

local RollPlate = {}
RollPlate.__index = RollPlate
local BAR = 0.075 -- share of the screen height

local function slide(object, seconds, goal)
	TweenService:Create(object, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal):Play()
end

function RollPlate.New(onSkip)
	local bars = Theme.Screen("CutsceneBars", 0)
	bars.ScreenInsets = Enum.ScreenInsets.None
	local screen = Theme.Screen("Cutscene", 3)
	local self = setmetatable({ Bars = {}, Screens = { bars, screen }, Screen = screen, Turn = 0 }, RollPlate)
	for _, y in { 0, 1 } do
		local bar = Theme.New("Frame", { Parent = bars, BorderSizePixel = 0, BackgroundColor3 = Theme.Ink, AnchorPoint = Vector2.new(0, y), Position = UDim2.fromScale(0, y), Size = UDim2.fromScale(1, 0) })
		slide(bar, 0.3, { Size = UDim2.fromScale(1, BAR) })
		table.insert(self.Bars, bar)
	end
	local small = Layout.Small
	local cap = Layout.Key("SPACE", "A")
	-- Above the Lucky Minute ticket, which has the corner on a computer
	local skip = Theme.Button({
		Name = "Skip", Parent = screen, Text = if cap then "SKIP  " else "SKIP", BackgroundColor3 = Theme.SteelLight, TextSize = if small then 20 else 24,
		TextXAlignment = if cap then Enum.TextXAlignment.Right else Enum.TextXAlignment.Center,
		AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -18, 1, if small then -14 else -76),
		Size = if small then UDim2.fromOffset(if cap then 136 else 92, 44) else UDim2.fromOffset(152, 44),
	})
	if cap then
		Theme.KeyCap({ Parent = skip, Text = cap, TextSize = 16, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 8, 0.5, -2), Size = UDim2.fromOffset(62, 26) })
	end
	skip.Activated:Connect(onSkip)
	self.Skip = skip
	return self
end

function RollPlate:_open()
	local small = Layout.Small
	local height = if small then 66 else 116
	local board = Sign.Board({
		Name = "Plate", Parent = self.Screen, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, if small then -30 else -84),
		Size = UDim2.fromOffset(if small then 270 else 450, height),
	}, if small then 3 else 5)
	self.Scale = Theme.New("UIScale", { Parent = board, Scale = 0.8 })
	slide(self.Scale, 0.15, { Scale = 1 })
	self.Frame = board:FindFirstChildOfClass("UIStroke")
	local inset = if small then 8 else 14
	local dial = height - inset * 2
	local _, wheel = Sign.Dial({ Name = "Dial", Parent = board, Position = UDim2.fromOffset(inset, inset), Size = UDim2.fromOffset(dial, dial) })
	self.Wheel = wheel
	local function line(y, share, props)
		props.Parent, props.Position, props.Size = board, UDim2.new(0, height, y, 0), UDim2.new(1, -height - inset, share, 0)
		return Theme.Text(props)
	end
	self.Title = line(0.06, 0.46, { FontFace = Theme.Font, TextSize = if small then 32 else 56 })
	self.Name = line(0.5, 0.22, { TextSize = if small then 17 else 27 })
	self.Detail = line(0.73, 0.2, { FontFace = Theme.Font, TextSize = if small then 15 else 23, TextColor3 = Theme.Gold })
	self.Board = board
end

-- One click of the dial
function RollPlate:Step(rarity)
	if not self.Board then
		self:_open()
	end
	self.Turn += 1
	self.Wheel.Rotation += if self.Turn % 2 == 0 then -70 else 110
	self.Title.Text, self.Title.TextColor3 = string.upper(rarity.Id), rarity.Color
	self.Name.Text = "???"
end

-- Shot into the air: nobody knows any more
function RollPlate:Mystery()
	if not self.Board then
		self:_open()
	end
	self.Title.Text, self.Title.TextColor3 = "???", Theme.White
	self.Name.Text = ""
	TweenService:Create(self.Wheel, TweenInfo.new(1.4, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Rotation = self.Wheel.Rotation + 1080 }):Play()
end

function RollPlate:Result(item, rarity, luck)
	if not self.Board then
		self:_open()
	end
	self.Title.Text, self.Title.TextColor3 = string.upper(rarity.Id), rarity.Color
	self.Name.Text = item.Name
	self.Detail.Text = string.format("%.1fx LUCK", luck)
	self.Frame.Color = rarity.Color
	self.Scale.Scale = 1.15
	slide(self.Scale, 0.2, { Scale = 1 })
end

function RollPlate:Close()
	self.Skip.Visible = false
	if self.Board then
		slide(self.Scale, 0.15, { Scale = 0 })
	end
	for _, bar in self.Bars do
		slide(bar, 0.25, { Size = UDim2.fromScale(1, 0) })
	end
	task.delay(0.3, function()
		for _, screen in self.Screens do
			screen:Destroy()
		end
	end)
end

return RollPlate
