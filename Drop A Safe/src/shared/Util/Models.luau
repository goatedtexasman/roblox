-- Builds safe and loot models out of parts. Everything is welded to PrimaryPart.
local Config = script.Parent.Parent.Config
local LootConfig = require(Config.Loot)
local PetConfig = require(Config.Pets)
local Fonts = require(script.Parent.Fonts)
local Format = require(script.Parent.Format)

local Models = {}

local function part(shape, size, color, material)
	local p = Instance.new("Part")
	p.Shape = Enum.PartType[shape]
	p.Size = size
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	return p
end

local function attach(model, root, p, offset, rotation)
	p.CFrame = root.CFrame * CFrame.new(offset)
	if rotation then -- degrees
		p.CFrame *= CFrame.Angles(math.rad(rotation.X), math.rad(rotation.Y), math.rad(rotation.Z))
	end
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1 = root, p
	weld.Parent = p
	p.Parent = model
end

-- For Roblox Plus members: polished, with a few glints
local function shine(model)
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.Reflectance = 0.3
		end
	end
	local glints = Instance.new("ParticleEmitter")
	glints.Name = "Glints"
	glints.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	glints.Color = ColorSequence.new(Color3.fromRGB(255, 240, 170))
	glints.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.5, 0.7), NumberSequenceKeypoint.new(1, 0) })
	glints.Lifetime = NumberRange.new(0.5, 0.9)
	glints.Rate = 7
	glints.Speed = NumberRange.new(0)
	glints.LightEmission = 1
	glints.LockedToPart = true
	glints.Shape = Enum.ParticleEmitterShape.Box
	glints.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	glints.Parent = model.PrimaryPart
	return model
end

function Models.Safe(tier, shiny)
	local model = Instance.new("Model")
	model.Name = tier.Name
	local body = part("Block", Vector3.new(5, 5, 5), tier.Color, tier.Material)
	body.Name = "Root"
	body.Parent = model
	model.PrimaryPart = body
	-- Blender model if it has been imported: ReplicatedStorage.SafeModels.<Id>, a Model of
	-- MeshParts whose pivot is the middle of body, which stays as the invisible collision box
	local imported = game:GetService("ReplicatedStorage"):FindFirstChild("SafeModels")
	local template = imported and imported:FindFirstChild(tier.Model or tier.Id)
	if template and template:IsA("Model") and template:FindFirstChildWhichIsA("BasePart", true) then
		body.Transparency = 1
		local origin = template:GetPivot()
		for _, source in template:GetDescendants() do
			if source:IsA("BasePart") then
				local p = source:Clone()
				p.Anchored, p.Massless = false, true
				if tier.Model then -- borrowed: its own colours. Color does not tint a texture, so the body goes plain
					local body = p:IsA("MeshPart") and p.TextureID ~= ""
					if body then
						p.TextureID, p.Material = "", Enum.Material.Metal
					end
					p.Color = if body then tier.Color else tier.Trim
				end
				p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
				p.CFrame = body.CFrame * origin:ToObjectSpace(source.CFrame)
				local weld = Instance.new("WeldConstraint")
				weld.Part0, weld.Part1 = body, p
				weld.Parent = p
				p.Parent = model
			end
		end
		return if shiny then shine(model) else model
	end
	attach(model, body, part("Block", Vector3.new(4, 4, 0.4), tier.Trim, Enum.Material.Metal), Vector3.new(0, 0, -2.6))
	attach(model, body, part("Ball", Vector3.new(1.4, 1.4, 1.4), Color3.fromRGB(240, 240, 240), Enum.Material.Metal), Vector3.new(0.6, 0, -2.8))
	attach(model, body, part("Block", Vector3.new(0.4, 2, 0.5), Color3.fromRGB(240, 240, 240), Enum.Material.Metal), Vector3.new(-1.2, 0, -3))
	for _, x in { -1.8, 1.8 } do
		for _, z in { -1.8, 1.8 } do
			attach(model, body, part("Block", Vector3.new(1, 0.4, 1), tier.Trim, Enum.Material.Metal), Vector3.new(x, -2.6, z))
		end
	end
	return if shiny then shine(model) else model
end

function Models.Loot(item)
	local model = Instance.new("Model")
	model.Name = item.Name
	local root = part("Block", Vector3.new(1, 1, 1), Color3.new(1, 1, 1))
	root.Name = "Root"
	root.Transparency = 1
	root.Parent = model
	model.PrimaryPart = root
	-- Blender model if it has been imported: ReplicatedStorage.LootModels.<Id>, a Model of
	-- MeshParts whose pivot is the item's origin. Otherwise draw it from Parts in the config.
	local imported = game:GetService("ReplicatedStorage"):FindFirstChild("LootModels")
	local template = imported and imported:FindFirstChild(item.Id)
	if template and template:IsA("Model") and template:FindFirstChildWhichIsA("BasePart", true) then
		local origin = template:GetPivot()
		for _, source in template:GetDescendants() do
			if source:IsA("BasePart") then
				local p = source:Clone()
				p.Anchored, p.Massless = false, true
				p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
				p.CFrame = root.CFrame * origin:ToObjectSpace(source.CFrame)
				local weld = Instance.new("WeldConstraint")
				weld.Part0, weld.Part1 = root, p
				weld.Parent = p
				p.Parent = model
			end
		end
		return model
	end
	for _, spec in item.Parts do
		attach(model, root, part(spec[1], spec[2], spec[4], spec[5]), spec[3], spec[6])
	end
	return model
end

-- A pet, anchored, standing on its pivot and facing -Z. The Blender model if it has been imported:
-- ReplicatedStorage.PetModels.<id>. Otherwise a round stand-in in the pet's colour.
function Models.Pet(id)
	local imported = game:GetService("ReplicatedStorage"):FindFirstChild("PetModels")
	local template = imported and imported:FindFirstChild(id)
	if template and template:IsA("Model") and template:FindFirstChildWhichIsA("BasePart", true) then
		return template:Clone()
	end
	local model = Instance.new("Model")
	model.Name = PetConfig[id].Name
	local color, dark, white = PetConfig[id].Color, Color3.fromRGB(30, 30, 40), Color3.new(1, 1, 1)
	local function piece(shape, size, at, tint)
		local p = part(shape, size, tint)
		p.Anchored, p.CFrame, p.Parent = true, CFrame.new(at), model
	end
	piece("Ball", Vector3.new(2.4, 2.4, 2.4), Vector3.new(0, 1.4, 0), color)
	for _, side in { -1, 1 } do
		piece("Ball", Vector3.new(0.7, 0.7, 0.7), Vector3.new(side * 0.8, 2.4, 0), color)
		piece("Ball", Vector3.new(0.8, 0.8, 0.8), Vector3.new(side * 0.6, 0.4, 0), color)
		piece("Ball", Vector3.new(0.5, 0.5, 0.5), Vector3.new(side * 0.45, 1.75, -1), white)
		piece("Ball", Vector3.new(0.26, 0.26, 0.26), Vector3.new(side * 0.45, 1.75, -1.2), dark)
	end
	model.WorldPivot = CFrame.new()
	return model
end

-- Floating words over something: lines are { {text, color}, ... }.
-- options (all optional): Name, Height above it in studs, Width in studs, MaxDistance, Plate (navy
-- board behind the words, made to sit on top of a Tag)
function Models.Label(adornee, lines, options)
	options = options or {}
	local width = options.Width or 9
	local gui = Instance.new("BillboardGui")
	gui.Name = options.Name or "Label"
	gui.Size = UDim2.fromScale(width, width * 0.133 * #lines)
	gui.StudsOffsetWorldSpace = Vector3.new(0, options.Height or 3.5, 0)
	gui.MaxDistance = options.MaxDistance or 130
	gui.LightInfluence = 0
	gui.Adornee = adornee
	if options.Plate then
		local plate = Instance.new("Frame")
		plate.Name = "Plate"
		plate.Size = UDim2.fromScale(1, 1)
		plate.BackgroundColor3 = Color3.fromRGB(40, 45, 75)
		plate.BorderSizePixel = 0
		plate.ZIndex = 0
		plate.Parent = gui
	end
	for i, line in lines do
		local text = Instance.new("TextLabel")
		text.Name = "Line" .. i
		text.BackgroundTransparency = 1
		text.Size = UDim2.fromScale(0.94, 1 / #lines)
		text.Position = UDim2.fromScale(0.03, (i - 1) / #lines)
		text.FontFace = Fonts.Title
		text.TextScaled = true
		text.Text = line[1]
		text.TextColor3 = line[2] or Color3.new(1, 1, 1)
		if not options.Plate then
			local stroke = Instance.new("UIStroke")
			stroke.Thickness = 2
			stroke.Parent = text
		end
		text.Parent = gui
	end
	gui.Parent = adornee
	return gui
end

-- Loot on the ground: everything, readable from far away
function Models.LootLabel(model, item)
	return Models.Label(model.PrimaryPart, {
		{ string.upper(item.Rarity), LootConfig.RarityById[item.Rarity].Color },
		{ item.Name },
		{ Format.Cash(item.Income) .. "/s", Color3.fromRGB(110, 255, 120) },
	}, { Height = 4 })
end

-- A solid tag with one short thing on it, readable from far away
function Models.Tag(adornee, text, color, height, width, maxDistance)
	local tag = Models.Label(adornee, { { text, Color3.fromRGB(24, 26, 42) } }, { Name = "Tag", Height = height, Width = width, MaxDistance = maxDistance })
	tag.Size = UDim2.fromScale(width, width * 0.3)
	local line = tag.Line1
	line.BackgroundTransparency, line.BackgroundColor3, line.BorderSizePixel = 0, color, 0
	line.UIStroke:Destroy()
	line.Size, line.Position = UDim2.fromScale(1, 1), UDim2.new()
	return tag
end

-- Loot on a pedestal: a price tag in the rarity's colour, and the name once you stand close.
-- A full base has ten of these side by side.
function Models.PedestalLabel(model, item)
	local color = LootConfig.RarityById[item.Rarity].Color
	Models.Tag(model.PrimaryPart, Format.Cash(item.Income) .. "/s", color, 3, 4.2, 110)
	Models.Label(model.PrimaryPart, { { string.upper(item.Rarity), color }, { item.Name } }, { Height = 4.4, Width = 6, MaxDistance = 26, Plate = true })
end

return Models
