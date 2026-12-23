-- A flat-topped hexagon without an image: three rectangles, each one side wide and as tall as the
-- hexagon, turned 0, 60 and 120 degrees. For a border, put a bigger one behind.
--   local hexagon = Hexagon.New({ Parent = frame }, 64, Theme.Gold)
-- It centres itself on its parent. Rotated frames ignore ClipsDescendants, so anything that has
-- to cut hexagons off at its edge must be a CanvasGroup.
local Theme = require(script.Parent.Theme)

local Hexagon = {}
local TALL = math.sqrt(3)

function Hexagon.New(props, side, color)
	local defaults = { Name = "Hexagon", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = Hexagon.Size(side) }
	for key, value in props do
		defaults[key] = value
	end
	local hexagon = Theme.New("Frame", defaults)
	for turn = 0, 120, 60 do
		Theme.New("Frame", {
			Parent = hexagon, BorderSizePixel = 0, BackgroundColor3 = color, Rotation = turn,
			AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.5, 1),
		})
	end
	return hexagon
end

-- The box around a hexagon
function Hexagon.Size(side)
	return UDim2.fromOffset(side * 2, side * TALL)
end

function Hexagon.Paint(hexagon, side, color)
	hexagon.Size = Hexagon.Size(side)
	for _, bar in hexagon:GetChildren() do
		bar.BackgroundColor3 = color
	end
end

-- Middle of the hexagon at { q, r } in a honeycomb. Config/Upgrades explains the coordinates.
function Hexagon.Place(at, side)
	return Vector2.new(at[1] * 1.5 * side, (at[2] + at[1] / 2) * TALL * side)
end

return Hexagon
