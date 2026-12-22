-- "LEGENDARY! Stolen Crown" for the player who dropped the safe. The rarer the loot, the longer
-- the roll, the bigger the text and the louder the finish. A new reveal replaces the old one.
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Theme = require(script.Parent.Parent.UI.Theme)
local Edge = require(script.Parent.Parent.UI.Edge)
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

-- Coloured rays turning behind the text
local function rays(parent, color, count)
	local wheel = Theme.New("Frame", { Name = "Rays", Parent = parent, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.4), Size = UDim2.fromOffset(0, 0), ZIndex = 0 })
	local length = if Layout.Small then 260 else 520
	for i = 1, count do
		Theme.New("Frame", {
			Parent = wheel, BackgroundColor3 = color, BorderSizePixel = 0, ZIndex = 0, AnchorPoint = Vector2.new(0.5, 0.5),
			Size = UDim2.fromOffset(length, if Layout.Small then 9 else 18), Rotation = i * 180 / count,
		}, { Theme.New("UIGradient", { Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, 0.35), NumberSequenceKeypoint.new(1, 1),
		}) }) })
	end
	TweenService:Create(wheel, TweenInfo.new(12, Enum.EasingStyle.Linear), { Rotation = 180 }):Play()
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

local function play(item, luck)
	local rarity = LootConfig.RarityById[item.Rarity]
	local rank = table.find(LootConfig.Rarities, rarity) or 1
	if current then
		current:Destroy()
	end
	local small = Layout.Small
	local grow = 1 + (rank - 1) * 0.07
	local frame = Theme.New("Frame", {
		Name = "Reveal", Parent = screen, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, if small then 0.42 else 0.36), Size = if small then UDim2.fromOffset(270, 84) else UDim2.fromOffset(460, 136),
	})
	current = frame
	local scale = Theme.New("UIScale", { Parent = frame, Scale = 0.2 })
	local title = Theme.Label({ Parent = frame, Size = UDim2.fromScale(1, 0.5), ZIndex = 2 })
	local name = Theme.Label({ Parent = frame, Position = UDim2.fromScale(0, 0.48), Size = UDim2.fromScale(1, 0.32), ZIndex = 2 })
	local detail = Theme.Label({ Parent = frame, TextColor3 = Theme.Gold, Position = UDim2.fromScale(0, 0.8), Size = UDim2.fromScale(1, 0.2), ZIndex = 2 })
	TweenService:Create(scale, TweenInfo.new(0.2, Enum.EasingStyle.Back), { Scale = 0.85 }):Play()

	-- Climb through the rarities on the way to the real one
	name.Text = "???"
	for step = 1, rank - 1 do
		local passing = LootConfig.Rarities[step]
		title.Text = string.upper(passing.Id) .. "?"
		title.TextColor3 = passing.Color
		Sounds.Play(Sounds.Tick, 0.8, 0.8 + step * 0.15)
		task.wait(0.09 + step * 0.015)
		if current ~= frame then
			return
		end
	end

	title.Text = string.upper(item.Rarity) .. "!"
	title.TextColor3 = rarity.Color
	name.Text = item.Name
	detail.Text = string.format("%.1fx luck. Go grab it!", luck)
	scale.Scale = 0.6 * grow
	TweenService:Create(scale, TweenInfo.new(0.35, Enum.EasingStyle.Back), { Scale = grow }):Play()
	Sounds.Chime(rank + 1, 1.2)
	if rank >= 3 then
		confetti(frame, rarity.Color, if Layout.Touch then rank * 3 else rank * 5)
		edge:SetColor(rarity.Color)
		edge:Flash(0.5 + rank * 0.15, 0.4 + rank * 0.07)
	end
	if rank >= 4 then
		rays(frame, rarity.Color, 7)
		CameraFx.Fov(rank * 2)
	end
	if rank >= 5 then
		CameraFx.Shake(0.25 * (rank - 3))
		Sounds.Play(Sounds.Boom, 0.8, 1.6)
	end

	task.wait(1.8 + rank * 0.25)
	if current == frame then
		current = nil
		TweenService:Create(scale, TweenInfo.new(0.2), { Scale = 0 }):Play()
		task.wait(0.2)
		frame:Destroy()
	end
end

function RevealController.Show(item, luck)
	task.spawn(play, item, luck)
end

return RevealController
