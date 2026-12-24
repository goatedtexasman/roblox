-- The looks of one helicopter, its rope, magnet and ball. Built on each screen for every player.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Items = require(ReplicatedStorage.Shared.Items)
local Haul = require(ReplicatedStorage.Shared.Haul)
local Looks = require(ReplicatedStorage.Shared.Looks)
local Helis = require(ReplicatedStorage.Shared.Helis)

local Rig = {}
Rig.__index = Rig

local function part(parent, size, color)
	local made = Instance.new("Part")
	made.Anchored = true
	made.CanCollide = false
	made.CanQuery = false
	made.Size = size
	made.Color = color
	made.Material = Enum.Material.SmoothPlastic
	made.Parent = parent
	return made
end

function Rig.new()
	local folder = Instance.new("Folder")
	folder.Name = "Rig"
	folder.Parent = workspace
	local body = Color3.fromRGB(140, 95, 70)
	return setmetatable({
		folder = folder,
		body = part(folder, Vector3.new(7, 5, 10), body),
		tail = part(folder, Vector3.new(1.5, 1.5, 9), body),
		rotor = part(folder, Vector3.new(20, 0.3, 1.5), Color3.fromRGB(40, 40, 40)),
		rope = part(folder, Vector3.new(0.4, 0.4, 1), Color3.fromRGB(30, 30, 30)),
		magnet = part(folder, Vector3.new(6, 3, 6), Color3.fromRGB(200, 50, 50)),
		-- A scrappy starter: bare skids and a patch over a hole
		patch = part(folder, Vector3.new(7.2, 2, 3), Color3.fromRGB(110, 110, 105)),
		left = part(folder, Vector3.new(0.5, 0.5, 11), Color3.fromRGB(50, 50, 50)),
		right = part(folder, Vector3.new(0.5, 0.5, 11), Color3.fromRGB(50, 50, 50)),
		pieces = {},
		spin = 0,
	}, Rig)
end

function Rig:setLook(look)
	-- Better helicopters are bigger
	local size = Helis[(look.heli or 0) + 1].size
	self.size = size
	self.body.Size = Vector3.new(7, 5, 10) * size
	self.tail.Size = Vector3.new(1.5, 1.5, 9) * size
	self.rotor.Size = Vector3.new(20 * size, 0.3, 1.5)
	self.patch.Size = Vector3.new(7.2, 2, 3) * size
	self.left.Size = Vector3.new(0.5, 0.5, 11) * size
	self.right.Size = self.left.Size
	local magnet = Looks.magnets[look.magnet + 1] or Looks.magnets[#Looks.magnets]
	self.magnet.Color = Color3.fromRGB(table.unpack(magnet[2]))
	for _, paint in Looks.paints do
		if paint.id == look.paint then
			self.body.Color = Color3.fromRGB(table.unpack(paint.color))
			self.tail.Color = self.body.Color
		end
	end
	-- The patch comes off with the old rust
	self.patch.Transparency = (look.paint == "rust" and (look.heli or 0) == 0) and 0 or 1
end

function Rig:setHaul(haul)
	for _, piece in self.pieces do
		piece:Destroy()
	end
	self.pieces = {}
	self.radius = Haul.radius(Items, haul)
	for i, id in haul do
		local item = Items[id]
		self.pieces[i] = part(self.folder, Vector3.new(item.x, item.y, item.z), Color3.fromRGB(table.unpack(item.color)))
	end
end

function Rig:update(dt, heli, magnet)
	self.spin += dt * 25
	self.body.CFrame = CFrame.new(heli)
	self.tail.CFrame = CFrame.new(heli + Vector3.new(0, 1, 9) * (self.size or 1))
	self.patch.CFrame = CFrame.new(heli + Vector3.new(0, -0.5, 1))
	self.left.CFrame = CFrame.new(heli + Vector3.new(-3, -3, 0) * (self.size or 1))
	self.right.CFrame = CFrame.new(heli + Vector3.new(3, -3, 0) * (self.size or 1))
	self.rotor.CFrame = CFrame.new(heli + Vector3.new(0, 3, 0) * (self.size or 1)) * CFrame.Angles(0, self.spin, 0)
	local length = (heli - magnet).Magnitude
	self.rope.Size = Vector3.new(0.4, 0.4, math.max(0.1, length))
	self.rope.CFrame = CFrame.lookAt((heli + magnet) / 2, magnet)
	self.magnet.CFrame = CFrame.new(magnet)

	-- The pile turns a little with the swing so it reads as a ball
	local lean = CFrame.new(magnet) * CFrame.Angles((magnet.Z - heli.Z) / 40, 0, (heli.X - magnet.X) / 40)
	for i, piece in self.pieces do
		local x, y, z = Haul.direction(i)
		local offset = i == 1 and Vector3.new(0, -3, 0) or Vector3.new(x, y, z) * (self.radius or 2)
		piece.CFrame = lean * CFrame.new(offset) * CFrame.Angles(i * 1.3, i * 2.1, i * 0.7)
	end
end

function Rig:destroy()
	self.folder:Destroy()
end

return Rig
