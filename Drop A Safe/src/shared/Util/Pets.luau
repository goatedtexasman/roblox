-- Which pet follows a player and what it gives. The server's PetService sets the player's Pet
-- attribute, only ever to a pet they own.
local Config = require(script.Parent.Parent.Config.Pets)

local Pets = {}

-- The pet out now, or nil
function Pets.Current(player)
	local id = player:GetAttribute("Pet")
	return if id then Config[id] else nil
end

-- One boost from Config/Pets, such as "Income". 0 without a pet that gives it.
function Pets.Boost(player, name)
	local pet = Pets.Current(player)
	return pet and pet.Boost[name] or 0
end

return Pets
