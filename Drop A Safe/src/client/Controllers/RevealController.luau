-- For a player who skipped the drop cutscene: a safe door swings open on the loot. The rarer it is, the
-- longer the roll. Confetti and the screen glow are saved for Legendary and up. A new reveal replaces the old one.
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Models = require(Shared.Util.Models)
local Theme = require(script.Parent.Parent.UI.Theme)
local Edge = require(script.Parent.Parent.UI.Edge)
local Sign = require(script.Parent.Parent.UI.Sign)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Layout = require(script.Parent.Parent.UI.Layout)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local RevealController = {}
local rng = Random.new()
local screen, edge
local current

function RevealController.Start()
	screen = Theme.Screen("Reveal", 3)
	edge = Edge.New("RevealEdge", Theme.Gold)
end

local function confetti(parent, color, count)
	local reach = if Layout.Small then 0.6 else 1
	for i = 1, count do
		local star = Theme.New("ImageLabel", {
			Parent = parent, BackgroundTransparency = 1, Image = Burst.Sparkle, ImageColor3 = if i % 3 == 0 then Theme.White else color,
			AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.4), Size = UDim2.fromOffset(34, 34),
		})
		local angle = rng:NextNumber(0, math.pi * 2)
		local distance = rng:NextNumber(130, 330) * reach
		TweenService:Create(star, TweenInfo.new(rng:NextNumber(0.6, 1.2), Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Position = UDim2.new(0.5, math.cos(angle) * distance, 0.4, math.sin(angle) * distance * 0.7), ImageTransparency = 1, Rotation = rng:NextNumber(-180, 180),
		}):Play()
	end
end

-- Screen effects for good loot, also used by the cutscene. Confetti flies out of parent. soft keeps the
-- colour at the screen edges faint, so it doesn't cover the loot.
function RevealController.Celebrate(parent, rarity, rank, soft)
	if rank >= 5 then
		confetti(parent, rarity.Color, if Layout.Touch then rank * 3 else rank * 5)
		edge:SetColor(rarity.Color)
		edge:Flash(0.5 + rank * 0.15, (0.4 + rank * 0.07) * (if soft then 0.4 else 1))
		CameraFx.Shake(0.25 * (rank - 3))
	end
	if rank >= 4 then
		CameraFx.Fov(rank * 2)
	end
end

local function play(item, luck)
	local rarity = LootConfig.RarityById[item.Rarity]
	local rank = table.find(LootConfig.Rarities, rarity) or 1
	if current then
		current:Destroy()
	end
	-- A safe with the loot inside, and the words under it
	local small = Layout.Small
	local side = if small then 104 else 200
	local frame = Theme.New("Frame", {
		Name = "Reveal", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0),
		Position = if small then UDim2.new(0.5, 0, 0, 42) else UDim2.fromOffset(0, 84) + UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(if small then 300 else 560, side + (if small then 74 else 140)),
	})
	current = frame
	local scale = Theme.New("UIScale", { Parent = frame, Scale = 0.7 })
	local safe = Theme.New("Frame", { Name = "Safe", Parent = frame, BackgroundColor3 = Theme.Ink, BorderSizePixel = 0, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(side, side), ZIndex = 2 }, {
		Theme.Corner(), Theme.Stroke(if small then 5 else 9, Theme.Steel, true),
	})
	local picture = Showcase.New({ Name = "Loot", Parent = safe, Size = UDim2.fromScale(1, 1) })
	Showcase.Set(picture, Models.Loot(item))
	local door = Theme.New("Frame", { Name = "Door", Parent = safe, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0, Size = UDim2.fromScale(1, 1), ZIndex = 2 }, { Theme.Corner() })
	Theme.New("Frame", { Parent = door, BackgroundTransparency = 1, Position = UDim2.fromScale(0.07, 0.07), Size = UDim2.fromScale(0.86, 0.86) }, { Theme.Corner(2), Theme.Stroke(2, Theme.SteelLight, true) })
	local dial, wheel = Sign.Dial({ Name = "Dial", Parent = door, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.5, 0.5) })
	local plate = Sign.Board({ Name = "Plate", Parent = frame, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, side + (if small then 8 else 14)), Size = if small then UDim2.fromOffset(220, 66) else UDim2.fromOffset(370, 122) }, if small then 3 else 5)
	local frameLine = plate:FindFirstChildOfClass("UIStroke")
	local function line(y, height, props)
		props.Parent, props.TextXAlignment = plate, Enum.TextXAlignment.Center
		props.Position, props.Size = UDim2.fromScale(0, y), UDim2.fromScale(1, height)
		return Theme.Text(props)
	end
	local title = line(0.04, 0.42, { FontFace = Theme.Font, TextSize = if small then 32 else 58 })
	local name = line(0.46, 0.27, { TextSize = if small then 18 else 30 })
	local detail = line(0.73, 0.2, { FontFace = Theme.Font, TextSize = if small then 15 else 25, TextColor3 = Theme.Gold })
	TweenService:Create(scale, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1 }):Play()

	-- Climb through the rarities on the way to the real one
	task.wait(0.2)
	if current ~= frame then
		return
	end
	for step = 1, rank - 1 do
		local passing = LootConfig.Rarities[step]
		title.Text = string.upper(passing.Id)
		title.TextColor3 = passing.Color
		Sounds.Cue("Tick", nil, 1, 0.8 + step * 0.15)
		wheel.Rotation += if step % 2 == 0 then -70 else 110
		task.wait(0.09 + step * 0.015)
		if current ~= frame then
			return
		end
	end

	-- The door swings open on its left hinge. Seen edge-on there is no dial.
	dial.Visible = false
	TweenService:Create(door, TweenInfo.new(0.3, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), { Size = UDim2.fromScale(0.07, 1), BackgroundColor3 = Theme.Ink }):Play()
	safe.BackgroundColor3 = rarity.Color:Lerp(Theme.Ink, 0.6)
	title.Text = string.upper(item.Rarity)
	title.TextColor3, frameLine.Color = rarity.Color, rarity.Color
	name.Text = item.Name
	detail.Text = string.format("%.1fx LUCK", luck)
	Sounds.Cue(item.Rarity)
	-- Everything below is only for the good stuff, so it means something
	RevealController.Celebrate(frame, rarity, rank)

	task.wait(1.8 + rank * 0.25)
	if current == frame then
		current = nil
		TweenService:Create(scale, TweenInfo.new(0.15), { Scale = 0 }):Play()
		task.wait(0.2)
		frame:Destroy()
	end
end

function RevealController.Show(item, luck)
	task.spawn(play, item, luck)
end

return RevealController
