-- Which pets a player owns, which one follows them and what it gives. The server's PetService sets
-- the attributes: Pet_<id> is true once bought, and Pet is the one that is out, only ever one they own.
local RunService = game:GetService("RunService")
local Config = require(script.Parent.Parent.Config.Pets)

local Pets = {}

function Pets.Attribute(id)
	return "Pet_" .. id
end

-- "Owned", "ForSale", or nil while it can't be bought yet
function Pets.State(player, id)
	if player:GetAttribute(Pets.Attribute(id)) == true then
		return "Owned"
	end
	return if Config[id].Id ~= 0 or RunService:IsStudio() then "ForSale" else nil
end

-- The pet out now, or nil
function Pets.Current(player)
	local id = player:GetAttribute("Pet")
	return if id then Config[id] else nil
end

-- One boost from Config/Pets, such as "HaulSpeed". 0 without a pet that gives it.
function Pets.Boost(player, name)
	local pet = Pets.Current(player)
	return pet and pet.Boost[name] or 0
end

return Pets
