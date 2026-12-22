-- Builds safe and loot models out of parts. Everything is welded to PrimaryPart.
local Config = script.Parent.Parent.Config
local LootConfig = require(Config.Loot)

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

function Models.Safe(tier)
	local model = Instance.new("Model")
	model.Name = tier.Name
	local body = part("Block", Vector3.new(5, 5, 5), tier.Color, tier.Material)
	body.Name = "Root"
	body.Parent = model
	model.PrimaryPart = body
	attach(model, body, part("Block", Vector3.new(4, 4, 0.4), tier.Trim, Enum.Material.Metal), Vector3.new(0, 0, -2.6))
	attach(model, body, part("Ball", Vector3.new(1.4, 1.4, 1.4), Color3.fromRGB(240, 240, 240), Enum.Material.Metal), Vector3.new(0.6, 0, -2.8))
	attach(model, body, part("Block", Vector3.new(0.4, 2, 0.5), Color3.fromRGB(240, 240, 240), Enum.Material.Metal), Vector3.new(-1.2, 0, -3))
	for _, x in { -1.8, 1.8 } do
		for _, z in { -1.8, 1.8 } do
			attach(model, body, part("Block", Vector3.new(1, 0.4, 1), tier.Trim, Enum.Material.Metal), Vector3.new(x, -2.6, z))
		end
	end
	return model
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

-- Floating name tag: { {text, color, size}, ... }
function Models.Label(adornee, lines, height)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Label"
	gui.Size = UDim2.fromScale(9, 1.2 * #lines)
	gui.StudsOffsetWorldSpace = Vector3.new(0, height or 3.5, 0)
	gui.MaxDistance = 130
	gui.LightInfluence = 0
	gui.Adornee = adornee
	for i, line in lines do
		local text = Instance.new("TextLabel")
		text.Name = "Line" .. i
		text.BackgroundTransparency = 1
		text.Size = UDim2.fromScale(1, 1 / #lines)
		text.Position = UDim2.fromScale(0, (i - 1) / #lines)
		text.Font = Enum.Font.FredokaOne
		text.TextScaled = true
		text.Text = line[1]
		text.TextColor3 = line[2] or Color3.new(1, 1, 1)
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = 2
		stroke.Parent = text
		text.Parent = gui
	end
	gui.Parent = adornee
	return gui
end

function Models.LootLabel(model, item, extra)
	local Format = require(script.Parent.Format)
	local rarity = LootConfig.RarityById[item.Rarity]
	local lines = {
		{ item.Rarity, rarity.Color },
		{ item.Name },
		{ Format.Cash(item.Income) .. "/s", Color3.fromRGB(110, 255, 120) },
	}
	if extra then
		table.insert(lines, { extra, Color3.fromRGB(255, 230, 120) })
	end
	return Models.Label(model.PrimaryPart, lines, 4)
end

return Models
