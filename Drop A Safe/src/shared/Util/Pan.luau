-- The Frying Pan's parts, for the tool in a player's hand and for pictures in the shop.
local Pans = require(script.Parent.Parent.Config.Pans)

local Pan = {}

-- Puts the parts into `parent` and returns the handle
function Pan.Build(parent, id)
	local look = Pans[id] or Pans.Iron
	local handle
	local function part(name, size, offset, color, material, shape)
		local made = Instance.new("Part")
		made.Name = name
		made.Shape = shape or Enum.PartType.Block
		made.Size = size
		made.Color = color
		made.Material = material
		made.CanCollide = false
		made.Massless = true
		if handle then
			made.CFrame = handle.CFrame * offset
			local weld = Instance.new("WeldConstraint")
			weld.Part0, weld.Part1 = handle, made
			weld.Parent = made
		end
		made.Parent = parent
		return made
	end
	handle = part("Handle", Vector3.new(0.4, 0.4, 2.4), nil, look.Handle, Enum.Material.SmoothPlastic)
	local flat = CFrame.new(0, 0, -2.2) * CFrame.Angles(0, 0, math.rad(90))
	part("Pan", Vector3.new(0.4, 2.4, 2.4), flat, look.Color, look.Material, Enum.PartType.Cylinder)
	if look.Dots then
		for i, at in { Vector2.new(0.5, 0.35), Vector2.new(-0.45, 0.5), Vector2.new(0.05, -0.55), Vector2.new(-0.6, -0.3), Vector2.new(0.65, -0.35) } do
			part("Dot" .. i, Vector3.new(0.46, 0.5, 0.5), flat * CFrame.new(0, at.X, at.Y), look.Dots, Enum.Material.SmoothPlastic, Enum.PartType.Cylinder)
		end
	end
	return handle
end

return Pan
