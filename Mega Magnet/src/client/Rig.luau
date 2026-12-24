-- The looks of one helicopter, its rope, magnet and ball. Built on each screen for every player.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Items = require(ReplicatedStorage.Shared.Items)
local Haul = require(ReplicatedStorage.Shared.Haul)
local Looks = require(ReplicatedStorage.Shared.Looks)
local Helis = require(ReplicatedStorage.Shared.Helis)
local Models = require(ReplicatedStorage.Shared.Models)

-- The models arrive with the rest of the place, which can be after this script starts
if not game:IsLoaded() then
	game.Loaded:Wait()
end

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
		worn = {}, -- the "heli" and "magnet" models in use, if there are any
		spin = 0,
	}, Rig)
end

-- Swaps in the model for a slot ("heli" or "magnet"). Without one, the blocks show instead.
function Rig:wear(slot, spec, blocks)
	local worn = self.worn[slot]
	if not (worn and worn.spec == spec) then
		if worn then
			worn.model:Destroy()
		end
		local folder = ReplicatedStorage:FindFirstChild("RigModels")
		local template = spec and folder and folder:FindFirstChild(spec.model)
		worn = nil
		if template then
			worn = { spec = spec, model = template:Clone(), offsets = {} }
			for _, mesh in worn.model:GetChildren() do
				worn.offsets[mesh] = mesh.CFrame
			end
			worn.model.Parent = self.folder
		end
		self.worn[slot] = worn
	end
	for _, block in blocks do
		block.Transparency = worn and 1 or 0
	end
	return worn
end

function Rig:place(worn, at)
	for mesh, offset in worn.offsets do
		local pivot = worn.spec[mesh.Name]
		if pivot then
			local turn = mesh.Name == "rotor" and CFrame.Angles(0, self.spin, 0) or CFrame.Angles(self.spin * 1.3, 0, 0)
			mesh.CFrame = CFrame.new(at + pivot) * turn * CFrame.new(-pivot) * offset
		else
			mesh.CFrame = CFrame.new(at) * offset
		end
	end
end

function Rig:setLook(look)
	-- Better helicopters are bigger
	local kind = Helis[(look.heli or 0) + 1]
	local size = kind.size
	self.size = size
	self.body.Size = Vector3.new(7, 5, 10) * size
	self.tail.Size = Vector3.new(1.5, 1.5, 9) * size
	self.rotor.Size = Vector3.new(20 * size, 0.3, 1.5)
	self.patch.Size = Vector3.new(7.2, 2, 3) * size
	self.left.Size = Vector3.new(0.5, 0.5, 11) * size
	self.right.Size = self.left.Size
	local magnet = Looks.magnets[look.magnet + 1] or Looks.magnets[#Looks.magnets]
	self:wear("magnet", Models.magnets[magnet[1]], { self.magnet })
	local worn = self:wear("heli", Models.helis[kind.name], { self.body, self.tail, self.rotor, self.left, self.right })
	self.magnet.Color = Color3.fromRGB(table.unpack(magnet[2]))
	for _, paint in Looks.paints do
		if paint.id == look.paint then
			self.body.Color = Color3.fromRGB(table.unpack(paint.color))
			self.tail.Color = self.body.Color
			local panels = worn and worn.model:FindFirstChild("paint")
			if panels then
				-- See-through where the paint shows, so one texture works with every color
				panels.Color = self.body.Color
				local skin = panels.Skins[paint.id == "rust" and "Rusty" or "Clean"]
				local on = panels:FindFirstChildOfClass("SurfaceAppearance")
				if not on or on.Name ~= skin.Name then
					if on then
						on:Destroy()
					end
					skin:Clone().Parent = panels
				end
			end
		end
	end
	-- The patch comes off with the old rust
	self.patch.Transparency = (not worn and look.paint == "rust" and (look.heli or 0) == 0) and 0 or 1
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
	local top, bottom = heli, magnet
	if self.worn.heli then
		self:place(self.worn.heli, heli)
		top += Vector3.new(0, self.worn.heli.spec.rope, 0)
	end
	if self.worn.magnet then
		self:place(self.worn.magnet, magnet)
		bottom += Vector3.new(0, self.worn.magnet.spec.rope, 0)
	end
	local length = (top - bottom).Magnitude
	self.rope.Size = Vector3.new(0.4, 0.4, math.max(0.1, length))
	self.rope.CFrame = CFrame.lookAt((top + bottom) / 2, bottom)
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
