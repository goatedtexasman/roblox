--[[
	DropZone
	Registry and geometry for parts tagged "DropZone".

	Tag a BasePart at the centre of each destination (its top surface = ground
	level of the zone). Attributes on the part:
	  Zone: number               1 = Main Street, 2 = Suburbs, ...  (default 1)
	  DestinationName: string    shown on the order card (default: part name)
	  Radius / BullseyeRadius    optional overrides of Config.DropZone
	The server sets ActiveForOrders (string, comma list of order ids) so clients
	can highlight active targets.

	A package is "inside" when its horizontal distance from the part's centre is
	within Radius and it is between the part's bottom and Height studs above it.
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local DropZone = {}

function DropZone.GetAll(): { BasePart }
	local list = {}
	for _, inst in CollectionService:GetTagged(Config.Tags.DropZone) do
		if inst:IsA("BasePart") and inst:IsDescendantOf(workspace) then
			table.insert(list, inst)
		end
	end
	return list
end

function DropZone.ZoneOf(part: BasePart): number
	return part:GetAttribute("Zone") or 1
end

function DropZone.NameOf(part: BasePart): string
	return part:GetAttribute("DestinationName") or part.Name
end

local function radii(part: BasePart): (number, number)
	return part:GetAttribute("Radius") or Config.DropZone.Radius, part:GetAttribute("BullseyeRadius") or Config.DropZone.BullseyeRadius
end

-- Returns inside, bullseye.
function DropZone.Check(part: BasePart, position: Vector3): (boolean, boolean)
	local localPos = part.CFrame:PointToObjectSpace(position)
	local flat = Vector2.new(localPos.X, localPos.Z).Magnitude
	local radius, bullseye = radii(part)
	local bottom = -part.Size.Y / 2 - 1
	local inside = flat <= radius and localPos.Y >= bottom and localPos.Y <= part.Size.Y / 2 + Config.DropZone.Height
	return inside, inside and flat <= bullseye
end

-- Zones whose number is <= maxZone.
function DropZone.GetUnlocked(maxZone: number): { BasePart }
	local list = {}
	for _, part in DropZone.GetAll() do
		if DropZone.ZoneOf(part) <= maxZone then
			table.insert(list, part)
		end
	end
	return list
end

return DropZone
