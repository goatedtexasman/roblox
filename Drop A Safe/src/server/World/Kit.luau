--[[
	Small helpers every map module builds with.

	Parts are GHOSTS by default: no collision, no raycasts, no touch, no shadow. Falling safes and
	players pass straight through them, so decoration can never spoil a drop.
	Wrap a part in Kit.Solid to make it real. Never make something collide without also letting
	rays hit it, or a safe would bounce off it instead of smashing.

	The looks come from Blender models (assets/map): Kit.Piece places one. They are ghosts too; what
	players hit are plain hidden parts, either Kit.Hull or the shapes in PieceHulls. If the models
	are not imported, those plain parts are drawn instead, so the game can still be played.
]]
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local Fonts = require(game:GetService("ReplicatedStorage").Shared.Util.Fonts)

local PieceHulls = require(script.Parent.PieceHulls)

local Kit = {}
local M = Enum.Material

function Kit.Folder(name, parent)
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function make(class, parent, name, size, cframe, color, material)
	local p = Instance.new(class)
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Size = size
	p.CFrame = cframe
	p.Color = color
	p.Material = material or M.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

function Kit.Solid(p)
	p.CanCollide = true
	p.CanQuery = true
	p.CanTouch = true
	p.CastShadow = true
	return p
end

function Kit.Block(parent, name, size, cframe, color, material)
	return make("Part", parent, name, size, cframe, color, material)
end

function Kit.Ball(parent, name, diameter, cframe, color, material)
	local p = make("Part", parent, name, Vector3.new(diameter, diameter, diameter), cframe, color, material)
	p.Shape = Enum.PartType.Ball
	return p
end

-- Cylinder whose axis is the X axis of cframe
function Kit.Wheel(parent, name, thickness, diameter, cframe, color, material)
	local p = make("Part", parent, name, Vector3.new(thickness, diameter, diameter), cframe, color, material)
	p.Shape = Enum.PartType.Cylinder
	return p
end

-- Upright cylinder, cframe is its centre
function Kit.Cylinder(parent, name, height, diameter, cframe, color, material)
	return Kit.Wheel(parent, name, height, diameter, cframe * CFrame.Angles(0, 0, math.rad(90)), color, material)
end

-- Flat triangle in the XY plane of cframe (its centre), pointing up, or down if asked
function Kit.Triangle(parent, name, width, height, thickness, cframe, color, material, down)
	local flip = if down then CFrame.Angles(0, 0, math.pi) else CFrame.new()
	local halves = {}
	for _, side in { -1, 1 } do
		local place = cframe * CFrame.new(side * width / 4, 0, 0) * CFrame.Angles(0, -side * math.pi / 2, 0) * flip
		table.insert(halves, make("WedgePart", parent, name, Vector3.new(thickness, height, width / 2), place, color, material))
	end
	return halves
end

local function model(name)
	local models = game:GetService("ServerStorage"):FindFirstChild("MapModels")
	return models and models:FindFirstChild(name)
end

-- A solid part that a piece is drawn over: hidden once that piece is imported
function Kit.Hull(p, piece)
	Kit.Solid(p)
	if model(piece) then
		p.Transparency = 1
		p.CastShadow = false
	end
	return p
end

-- Placed many times, and nobody misses their shadow. It would cost phones a lot.
local SHADOWLESS = { Pedestal = true, LuckBoard = true, CoreSign = true, TitleSign = true }

--[[
	Places a Blender piece and the hidden shapes that belong to it. cframe is the piece's origin.
	options (all optional): Scale (number or Vector3), Name for the parts, NoShadow, NoHulls
]]
function Kit.Piece(parent, name, cframe, options)
	options = options or {}
	local noShadow = options.NoShadow or SHADOWLESS[name] or name:match("Truss$") ~= nil
	local scale = options.Scale or 1
	if type(scale) == "number" then
		scale = Vector3.new(scale, scale, scale)
	end
	local source = model(name)
	for _, mesh in if source then source:GetChildren() else {} do
		local p = mesh:Clone()
		p.Name = options.Name or name
		p.Size = mesh.Size * scale
		p.CFrame = cframe * CFrame.new(mesh.Position * scale) * mesh.CFrame.Rotation
		-- Small ones are left to LightingSetup, which lets phones skip their shadow
		p.CastShadow = not noShadow and p.Material ~= M.Neon and math.max(p.Size.X, p.Size.Y, p.Size.Z) > 7
		if noShadow then
			p:SetAttribute("NoShadow", true)
		end
		p.Parent = parent
	end
	for _, hull in if options.NoHulls then {} else PieceHulls[name] or {} do
		if hull.Ghost and source then
			continue
		end
		local place = cframe * CFrame.new(hull.At * scale) * CFrame.Angles(0, math.rad(hull.Turn), 0)
		local size, hullName = hull.Size * scale, (options.Name or name) .. "Hull"
		local p
		if hull.Kind == "cyl" then
			p = Kit.Cylinder(parent, hullName, size.Y, size.X, place, hull.Color)
		elseif hull.Kind == "ball" then
			p = Kit.Ball(parent, hullName, size.X, place, hull.Color)
		else
			p = Kit.Block(parent, hullName, size, place, hull.Color)
		end
		if not hull.Ghost then
			Kit.Hull(p, name)
		end
	end
end

-- Text covering one face of a part. The label is <part>.SurfaceGui.Text
function Kit.Text(part, face, text, color, pixelsPerStud)
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = pixelsPerStud or 30
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Name = "Text"
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(0.94, 0.9)
	label.BackgroundTransparency = 1
	label.FontFace = Fonts.Title
	label.TextScaled = true
	label.TextColor3 = color
	label.Text = text
	label.Parent = gui
	gui.Parent = part
	return label
end

function Kit.PlotAngle(index)
	return (index - 1) / World.PlotCount * math.pi * 2
end

-- Centre of a base's pad. -Z faces the tower.
function Kit.PlotFrame(index)
	local angle = Kit.PlotAngle(index)
	local position = Vector3.new(math.sin(angle), 0, math.cos(angle)) * World.PlotRadius
	return CFrame.lookAt(position + Vector3.new(0, 0.5, 0), Vector3.new(0, 0.5, 0))
end

return Kit
