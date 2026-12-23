-- What is on screen during the drop cutscene: two black film bars, a skip button in the
-- lower one, and once the safe lands a sign with a safe dial. The dial has one mark per rarity and its
-- needle points at the one showing. Every rarity the safe climbs stamps the sign, harder each time. Then
-- the loot's name takes the big line and is typed out and its price counts up. Legendary and up gets a bigger sign with chasing bulbs.
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Reveal = require(Shared.Config.Reveal)
local Format = require(Shared.Util.Format)
local Theme = require(script.Parent.Theme)
local Layout = require(script.Parent.Layout)
local Sign = require(script.Parent.Sign)

local RollPlate = {}
RollPlate.__index = RollPlate
local BAR = 0.13 -- share of the screen height: leaves the shape of a cinema screen on a normal monitor
local BLACK = Color3.new()
local GAP = 8 -- pixels between the sign and the bar
local LETTER = 0.03 -- seconds for each letter of the loot's name
local COUNT = 0.5 -- seconds for the price to count up
local SWING = TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

local function slide(object, seconds, goal)
	TweenService:Create(object, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal):Play()
end

function RollPlate.New(onSkip)
	local bars = Theme.Screen("CutsceneBars", 0)
	bars.ScreenInsets = Enum.ScreenInsets.None
	local screen = Theme.Screen("Cutscene", 3)
	local self = setmetatable({ Bars = {}, Screens = { bars, screen }, Screen = screen }, RollPlate)
	for _, y in { 0, 1 } do
		local bar = Theme.New("Frame", { Parent = bars, BorderSizePixel = 0, BackgroundColor3 = BLACK, AnchorPoint = Vector2.new(0, y), Position = UDim2.fromScale(0, y), Size = UDim2.fromScale(1, 0) })
		slide(bar, 0.3, { Size = UDim2.fromScale(1, BAR) })
		table.insert(self.Bars, bar)
	end
	local small = Layout.Small
	local cap = Layout.Key("SPACE", "A")
	local capWidth = if not cap then 0 elseif #cap > 1 then 62 else 28
	local skip = Theme.New("TextButton", {
		Name = "Skip", Parent = screen, Text = "", BackgroundColor3 = Theme.Board, BorderSizePixel = 0,
		AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -18, 1 - BAR / 2, 0),
		Size = UDim2.fromOffset(if cap then capWidth + 66 else 92, if small then 44 else 36),
	}, { Theme.Corner(), Theme.Stroke(2.5, Theme.SteelLight, true) })
	if cap then
		Theme.KeyCap({ Parent = skip, Text = cap, TextSize = 16, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 9, 0.5, 0), Size = UDim2.fromOffset(capWidth, 26) })
	end
	Theme.Text({
		Parent = skip, Text = "SKIP", FontFace = Theme.Font, TextSize = if small then 24 else 20, TextXAlignment = Enum.TextXAlignment.Center,
		Position = UDim2.fromOffset(if cap then capWidth + 9 else 0, 0), Size = UDim2.new(1, if cap then -capWidth - 9 else 0, 1, 0),
	})
	skip.Activated:Connect(onSkip)
	self.Skip = skip
	return self
end

-- Where the needle points for a rarity, in degrees: Common bottom left, Secret bottom right
local function angle(rank)
	local count = #LootConfig.Rarities
	return -135 + 270 * (rank - 1) / (count - 1)
end

-- Everything on it is turned around the middle, so each piece sits in its own full-size frame
local function needleDial(parent, inset, size)
	local dial = Theme.New("Frame", { Name = "Dial", Parent = parent, BorderSizePixel = 0, BackgroundColor3 = Theme.Steel, Position = UDim2.fromOffset(inset, inset), Size = UDim2.fromOffset(size, size) }, {
		Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }), Theme.Stroke(2, Theme.Ink, true),
	})
	local function arm(rotation)
		return Theme.New("Frame", { Parent = dial, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Rotation = rotation })
	end
	for rank, rarity in LootConfig.Rarities do
		Theme.New("Frame", { Parent = arm(angle(rank)), BorderSizePixel = 0, BackgroundColor3 = rarity.Color, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.05), Size = UDim2.fromScale(0.13, 0.17) })
	end
	local needle = arm(angle(1))
	needle.Name = "Needle"
	Theme.New("Frame", { Parent = needle, BorderSizePixel = 0, BackgroundColor3 = Theme.White, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 0.55), Size = UDim2.fromScale(0.09, 0.34) })
	Theme.New("Frame", { Parent = dial, BorderSizePixel = 0, BackgroundColor3 = Theme.SteelLight, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.24, 0.24) }, { Theme.New("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
	return needle
end

function RollPlate:_open()
	local small = Layout.Small
	local height = if small then 66 else 116
	self.Height = height
	-- Just wide enough for the longest rarity. It grows for the result.
	local board = Sign.Board({
		Name = "Plate", Parent = self.Screen, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1 - BAR, -GAP),
		Size = UDim2.fromOffset(if small then 200 else 350, height),
	}, if small then 3 else 5)
	self.Scale = Theme.New("UIScale", { Parent = board, Scale = 0.8 })
	slide(self.Scale, 0.15, { Scale = 1 })
	self.Frame = board:FindFirstChildOfClass("UIStroke")
	local inset = if small then 8 else 14
	-- The words keep their height at the bottom when the board grows upwards
	local row = Theme.New("Frame", { Name = "Row", Parent = board, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, height) })
	self.Needle = needleDial(row, inset, height - inset * 2)
	local function line(y, share, props)
		props.Parent, props.Position, props.Size = row, UDim2.new(0, height, y, 0), UDim2.new(1, -height - inset, share, 0)
		return Theme.Text(props)
	end
	self.Title = line(0, 1, { Name = "Title", FontFace = Theme.Font, TextSize = if small then 34 else 60 })
	self.Name = line(0.6, 0.28, { Name = "Item", TextSize = if small then 17 else 27 })
	local right = Enum.TextXAlignment.Right
	self.Price = line(0.08, 0.5, { Name = "Price", FontFace = Theme.Font, TextSize = if small then 26 else 44, TextColor3 = Theme.Green, TextXAlignment = right })
	-- Hangs from its right edge, so that it pops towards the middle of the sign
	self.Price.AnchorPoint, self.Price.Position = Vector2.new(1, 0.5), UDim2.new(1, -inset, 0.33, 0)
	self.PriceScale = Theme.New("UIScale", { Parent = self.Price })
	self.Small = if small then 17 else 27
	self.Luck = line(0.6, 0.28, { Name = "Luck", FontFace = Theme.Font, TextSize = if small then 15 else 23, TextColor3 = Theme.Gold, TextXAlignment = right })
	self.Board = board
end

-- Swings the needle to a rarity and puts its name up
function RollPlate:_point(rarity)
	TweenService:Create(self.Needle, SWING, { Rotation = angle(Reveal.Rank(rarity.Id)) }):Play()
	self.Title.Text, self.Title.TextColor3 = string.upper(rarity.Id), rarity.Color
end

-- One rarity up: the sign gets stamped, harder for each rank
function RollPlate:Step(rarity)
	if not self.Board then
		self:_open()
	end
	self:_point(rarity)
	self.Scale.Scale = 1.05 + 0.04 * Reveal.Rank(rarity.Id)
	slide(self.Scale, 0.22, { Scale = 1 })
end

-- Makes room under the rarity for the loot's name
function RollPlate:_split()
	self.Title.Position, self.Title.Size = UDim2.new(0, self.Height, 0.08, 0), UDim2.new(self.Title.Size.X, UDim.new(0.5, 0))
end

-- Shot into the air: the rarity is known, but not what it is
function RollPlate:Mystery()
	if not self.Board then
		self:_open()
	end
	if self.Name.Text == "???" then
		return -- said so already, when it launched
	end
	self:_split()
	self.Name.Text = "???"
end

function RollPlate:Result(item, rarity, luck)
	if not self.Board then
		self:_open()
	end
	local small, rank = Layout.Small, Reveal.Rank(rarity.Id)
	self:_point(rarity)
	-- What you got is the big line now. The rarity and the numbers go under it.
	self.Name.FontFace, self.Name.TextSize = self.Title.FontFace, if small then 28 else 50
	self.Name.Position, self.Name.Size = UDim2.new(0, self.Height, 0.08, 0), UDim2.new(self.Name.Size.X, UDim.new(0.5, 0))
	self.Title.TextSize = self.Small
	self.Title.Position, self.Title.Size = UDim2.new(0, self.Height, 0.62, 0), UDim2.new(self.Title.Size.X, UDim.new(0.28, 0))
	self.Price.TextSize = if small then 20 else 32
	self.Price.Position, self.Price.Size = UDim2.new(1, self.Price.Position.X.Offset, 0.76, 0), UDim2.new(self.Price.Size.X, UDim.new(0.3, 0))
	self.Luck.Position = self.Luck.Position + UDim2.fromOffset(if small then -84 else -150, 0)
	self.Luck.Text = string.format("%.1fx LUCK", luck)
	self.Frame.Color = rarity.Color
	local width, height = if small then 340 else 570, self.Height
	if rank >= Reveal.LaunchRank then
		local bulb = if small then 7 else 12
		height += bulb * 2
		local chase = Sign.Bulbs({ Name = "Bulbs", Parent = self.Board, Position = UDim2.fromOffset(0, if small then 3 else 6), Size = UDim2.new(1, 0, 0, bulb * 2) }, 16, bulb)
		task.spawn(function()
			while self.Board.Parent do
				chase()
				task.wait(0.16)
			end
		end)
	end
	self.Board.Size = UDim2.fromOffset(width, height)
	self.Scale.Scale = 1.15
	slide(self.Scale, 0.2, { Scale = 1 })
	self:_write(item)
end

-- Types the name and counts the price up at the same time. Goes by the clock, so a slow phone
-- skips letters instead of falling behind.
function RollPlate:_write(item)
	local letters = utf8.len(item.Name) or #item.Name
	self.Name.MaxVisibleGraphemes = 0
	self.Name.Text = item.Name
	task.spawn(function()
		local start, counting = os.clock(), true
		while not self.Closed do
			local elapsed = os.clock() - start
			local typed = math.floor(elapsed / LETTER)
			self.Name.MaxVisibleGraphemes = if typed < letters then typed else -1
			if counting then
				local left = 1 - math.min(elapsed / COUNT, 1)
				counting = left > 0
				self.Price.Text = Format.Cash(item.Income * (1 - left * left)) .. "/s"
				if not counting then
					self.PriceScale.Scale = 1.3
					slide(self.PriceScale, 0.25, { Scale = 1 })
				end
			end
			if typed >= letters and not counting then
				break
			end
			task.wait()
		end
	end)
end

function RollPlate:Close()
	self.Closed = true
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
