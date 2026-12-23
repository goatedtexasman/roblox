--[[
	Map.Leaderboard: the big board of the richest and most reborn players. Where it stands is
	Config.World.Leaderboard. LeaderboardService fills in the rows, which it finds as
	Map.Leaderboard.Board.SurfaceGui.<Cash|Rebirths>.Row<n>.<Face|Player|Value>
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local World = require(Shared.Config.World)
local Fonts = require(Shared.Util.Fonts)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local LeaderboardBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local YELLOW = C(255, 200, 40)
local GOLD = C(255, 225, 80)
local NAVY = C(40, 45, 75)
local INSET = C(29, 32, 56)
local WIDTH, HEIGHT = 20, 14
local PIXELS = 40 -- per stud
local MEDALS = { C(255, 205, 60), C(205, 215, 230), C(225, 145, 85) }

local function make(class, props)
	local instance = Instance.new(class)
	for key, value in props do
		if key ~= "Parent" then
			instance[key] = value
		end
	end
	instance.Parent = props.Parent
	return instance
end

local function text(props)
	props.BackgroundTransparency = 1
	props.TextScaled = true
	props.FontFace = props.FontFace or Fonts.Title
	props.TextColor3 = props.TextColor3 or WHITE
	return make("TextLabel", props)
end

local function column(gui, name, title, x)
	local list = make("Frame", { Name = name, Parent = gui, BackgroundTransparency = 1, Position = UDim2.fromScale(x, 0.19), Size = UDim2.fromScale(0.465, 0.78) })
	text({ Name = "Title", Parent = list, Text = title, TextColor3 = GOLD, Size = UDim2.fromScale(1, 0.11) })
	local height = 0.87 / World.Leaderboard.Rows
	for i = 1, World.Leaderboard.Rows do
		local row = make("Frame", {
			Name = "Row" .. i, Parent = list, BorderSizePixel = 0, BackgroundColor3 = INSET,
			Position = UDim2.fromScale(0, 0.13 + (i - 1) * height), Size = UDim2.fromScale(1, height * 0.88),
		})
		text({ Name = "Rank", Parent = row, Text = tostring(i), TextColor3 = MEDALS[i] or C(178, 184, 210), Position = UDim2.fromScale(0.02, 0.12), Size = UDim2.fromScale(0.09, 0.76) })
		make("ImageLabel", { Name = "Face", Parent = row, BackgroundTransparency = 1, SizeConstraint = Enum.SizeConstraint.RelativeYY, Position = UDim2.fromScale(0.13, 0), Size = UDim2.fromScale(1, 1) })
		text({ Name = "Player", Parent = row, Text = "", FontFace = Fonts.Body, TextXAlignment = Enum.TextXAlignment.Left, Position = UDim2.fromScale(0.3, 0.1), Size = UDim2.fromScale(0.42, 0.8) })
		text({ Name = "Value", Parent = row, Text = "", TextColor3 = C(110, 255, 120), TextXAlignment = Enum.TextXAlignment.Right, Position = UDim2.fromScale(0.73, 0.06), Size = UDim2.fromScale(0.25, 0.88) })
	end
end

function LeaderboardBuilder.Build(map)
	local model = Kit.Folder("Leaderboard", map)
	local decor = Kit.Folder("Decor", model)
	local spot = World.Leaderboard
	-- +Z is the side people read
	local at = CFrame.new(spot.Position + V(0, 3.5 + HEIGHT / 2, 0)) * CFrame.Angles(0, math.rad(spot.Turn), 0)

	for _, side in { -1, 1 } do
		Kit.Block(decor, "Post", V(1.4, 8, 1.4), at * CFrame.new(side * (WIDTH / 2 - 3), -HEIGHT / 2, -0.8), WHITE)
		Kit.Block(decor, "Foot", V(3, 1, 3), at * CFrame.new(side * (WIDTH / 2 - 3), -HEIGHT / 2 - 3.4, -0.8), C(60, 70, 110))
	end
	Kit.Block(decor, "Frame", V(WIDTH + 1.4, HEIGHT + 1.4, 0.8), at, YELLOW)
	local board = Kit.Block(model, "Board", V(WIDTH, HEIGHT, 1.6), at, NAVY)
	for i = 0, 6 do
		Kit.Ball(decor, "Bulb", 1.1, at * CFrame.new(-WIDTH / 2 + i * WIDTH / 6, HEIGHT / 2 + 0.4, 0.4), if i % 2 == 0 then C(255, 245, 190) else C(255, 120, 120), M.Neon)
	end

	local gui = make("SurfaceGui", { Parent = board, Face = Enum.NormalId.Back, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = PIXELS, LightInfluence = 0 })
	text({ Name = "Title", Parent = gui, Text = "TOP HAULERS", Position = UDim2.fromScale(0.05, 0.025), Size = UDim2.fromScale(0.9, 0.145) })
	column(gui, "Cash", "MOST CASH", 0.025)
	column(gui, "Rebirths", "REBIRTHS", 0.51)
end

return LeaderboardBuilder
