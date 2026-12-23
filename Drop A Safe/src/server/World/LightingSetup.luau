-- Puts Config.Lighting on the place and the map: sun and colours, small shadows, bounce lights
-- and a little shine. Safe to call again: it reuses its own effects.
local Lighting = game:GetService("Lighting")
local CollectionService = game:GetService("CollectionService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Lighting)
local Tower = require(Shared.Config.Tower)

local LightingSetup = {}
local M = Enum.Material

local function applySky()
	for key, value in Config.Base do
		-- LightingStyle and quality can only be set in Studio. In a live server they are already
		-- saved in the place, and an error here would stop the whole map from being built.
		pcall(function()
			Lighting[key] = value
		end)
	end
	pcall(function()
		(Lighting :: any).AmbientOcclusionIntensity = Config.AmbientOcclusion
	end)
	for class, props in Config.Effects do
		local effect = Lighting:FindFirstChildOfClass(class)
		if not effect then
			effect = Instance.new(class)
			effect.Parent = Lighting
		end
		for key, value in props do
			effect[key] = value
		end
	end
end

-- Kit gives decoration no shadow, which makes it float. Turn it on for everything that is
-- not see-through, glowing or paint-thin. The tag lets phones turn it off again.
local function addSmallShadows(map)
	for _, part in map:GetDescendants() do
		if part:IsA("BasePart") and not part.CastShadow and not Config.NoShadow[part.Name] and not part:GetAttribute("NoShadow") then
			local size = part.Size
			local thin = math.min(size.X, size.Y, size.Z) <= 0.3
			local glows = part.Material == M.Neon or part.Material == M.ForceField
			if not thin and not glows and part.Transparency < 0.1 then
				part.CastShadow = true
				CollectionService:AddTag(part, "SmallShadow")
			end
		end
	end
end

local function addShine(map)
	for _, part in map:GetDescendants() do
		if part:IsA("BasePart") and Config.Shine[part.Name] then
			part.Reflectance = Config.Shine[part.Name]
		end
	end
end

local function bounceLight(parent, position, color)
	local at = Instance.new("Attachment")
	at.Name = "Bounce"
	at.Parent = parent
	at.WorldPosition = position
	local light = Instance.new("PointLight")
	light.Color = color
	light.Brightness, light.Range, light.Shadows = Config.Bounce.Brightness, Config.Bounce.Range, false
	light.Parent = at
end

local function addBounceLights(map)
	for i = 0, #Tower.Heights do
		local floor = map.Tower:FindFirstChild("Floor" .. i) or map.Ground.Plaza
		local color = if i == 0 then Config.Bounce.Ground else floor.Color:Lerp(Color3.new(1, 1, 1), 0.35)
		local y = Tower.Heights[i] or 0
		for _, side in { -1, 1 } do
			bounceLight(floor, Vector3.new(side * 16, y + 15, side * -16), color)
		end
	end
end

function LightingSetup.Apply(map)
	applySky()
	addSmallShadows(map)
	addShine(map)
	addBounceLights(map)
end

return LightingSetup
