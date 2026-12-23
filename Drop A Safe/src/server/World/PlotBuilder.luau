-- Map.Plots: one base per player and Grandpa's Garage (the last plot).
-- Decoration goes in Plot<n>.Decor so it never mixes with the parts PlotService looks up.
local Shared = game:GetService("ReplicatedStorage").Shared
local World = require(Shared.Config.World)
local Models = require(Shared.Util.Models)
local Kit = require(game:GetService("ServerScriptService").Server.World.Kit)

local PlotBuilder = {}
local C = Color3.fromRGB
local M = Enum.Material
local V = Vector3.new
local WHITE = C(250, 250, 250)
local COLORS = { C(255, 85, 85), C(255, 155, 45), C(255, 215, 50), C(80, 215, 110), C(65, 175, 255), C(170, 105, 255) }
local PIECES = { "BaseRed", "BaseOrange", "BaseYellow", "BaseGreen", "BaseBlue", "BasePurple" }
local OLD_WOOD = C(150, 105, 70)

-- frame: centre of the pad. The pad's top is at +0.5, the grass at -0.5.

local function decorateGarage(decor, floor)
	Kit.Piece(decor, "GarageJunk", floor)
	local sign = Kit.Block(decor, "GarageSign", V(28, 5, 0.2), floor * CFrame.new(0, 20.5, -24.9) * CFrame.Angles(0, 0, math.rad(-2.5)), C(60, 45, 40))
	Kit.Text(sign, Enum.NormalId.Front, "GRANDPA'S GARAGE", C(255, 215, 110), 25)
	local warning = Kit.Block(decor, "WarningSign", V(9, 4.4, 0.2), floor * CFrame.new(-19, 6.4, -28.48) * CFrame.Angles(0, 0, math.rad(4)), C(245, 235, 210))
	Kit.Text(warning, Enum.NormalId.Front, "KEEP OUT\n(nap time)", C(210, 50, 50), 30)

	-- Light from the bulbs in the model
	for _, x in { -18, 0, 18 } do
		local at = Instance.new("Attachment")
		at.Name = "Bulb"
		at.Parent = sign
		at.WorldPosition = (floor * CFrame.new(x, 15, 6)).Position
		local light = Instance.new("PointLight")
		light.Range = 28
		light.Brightness = 1.4
		light.Color = C(255, 220, 160)
		light.Parent = at
	end
end

local function buildPlot(plots, i)
	local isGarage = i == World.PlotCount
	local color = if isGarage then OLD_WOOD else COLORS[(i - 1) % #COLORS + 1]
	local piece = if isGarage then "Garage" else PIECES[(i - 1) % #PIECES + 1]
	local frame = Kit.PlotFrame(i)
	local floor = frame * CFrame.new(0, 0.5, 0) -- where players walk
	local size = World.PlotSize
	local plot = Instance.new("Model")
	plot.Name = "Plot" .. i
	plot:SetAttribute("Index", i)
	plot.Parent = plots

	local pad = Kit.Hull(Kit.Block(plot, "Pad", size, frame, if isGarage then C(165, 160, 160) else color:Lerp(WHITE, 0.3)), piece)
	plot.PrimaryPart = pad
	for _, side in { -1, 1 } do
		Kit.Hull(Kit.Block(plot, "Wall", V(1.5, 9, size.Z), frame * CFrame.new(side * size.X / 2, 4.5, 0), color), piece)
	end
	Kit.Hull(Kit.Block(plot, "Wall", V(size.X, 9, 1.5), frame * CFrame.new(0, 4.5, size.Z / 2), color), piece)

	for slot = 1, 10 do
		local column = (slot - 1) % 5
		local row = math.floor((slot - 1) / 5)
		local place = frame * CFrame.new((column - 2) * 11, 1.7, 14 - row * 15)
		local pedestal = Kit.Hull(Kit.Block(plot, "Slot" .. slot, V(5, 2.5, 5), place, C(245, 245, 250)), "Pedestal")
		Kit.Piece(pedestal, "Pedestal", place * CFrame.new(0, -1.25, 0)) -- inside it, so PlotService can fade it
		pedestal:SetAttribute("Slot", slot)
	end

	local spawn = Kit.Solid(Kit.Block(plot, "Spawn", V(8, 0.4, 8), frame * CFrame.new(0, 0.2, -13), color, M.Neon)) -- under the carpet: the SpawnPad piece marks it
	spawn.CanCollide = false
	spawn.CastShadow = false
	local lock = Kit.Solid(Kit.Block(plot, "LockPad", V(7, 0.5, 7), frame * CFrame.new(22, 0.7, -17), C(255, 70, 70), M.Neon))
	Kit.Text(lock, Enum.NormalId.Top, "LOCK", WHITE, 30).Rotation = -90 -- reads right as you walk in
	-- PromptController writes the seconds here while the lock is on or recharging
	Models.Label(lock, { { "" } }, { Height = 7, Width = 5, MaxDistance = 60 })

	local dome = Kit.Block(plot, "Shield", V(size.X + 2, 16, size.Z + 2), frame * CFrame.new(0, 8, 0), C(80, 190, 255), M.ForceField)
	dome.Transparency = 1

	local sign = Kit.Solid(Kit.Block(plot, "Sign", V(26, 5, 1), frame * CFrame.new(0, 12, size.Z / 2), C(30, 32, 45)))
	Kit.Text(sign, Enum.NormalId.Front, "Empty base", if isGarage then C(255, 215, 110) else color, 30)

	local decor = Kit.Folder("Decor", plot)
	Kit.Piece(decor, piece, floor)
	Kit.Piece(decor, "SpawnPad", frame * CFrame.new(0, 0.17, -13))
	Kit.Piece(lock, "LockPad", frame * CFrame.new(22, 0.45, -17)) -- in the pad, so it goes when the pad goes
	if isGarage then
		decorateGarage(decor, floor)
	end
end

function PlotBuilder.Build(map)
	local plots = Kit.Folder("Plots", map)
	for i = 1, World.PlotCount do
		buildPlot(plots, i)
	end
end

return PlotBuilder
