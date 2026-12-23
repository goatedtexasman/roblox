--[[
	Pets, sold on the PETS side of the shop: bought once with Robux and kept forever. Each is a known
	pet, never a random one. A player can own them all, but only one follows them at a time, so boosts
	never pile up.

	Id is a developer product id, not a game pass, because Roblox also sells passes outside the game.
	Roblox doesn't remember who owns a product, so KeptService saves it. While Id is 0 the pet is hidden
	in the live game, and free and pretend in Studio. Price only shows while Id is 0.

	Every boost is a fixed amount, not a multiplier: a real help before the first rebirth, a small one
	later. Keep it that way, and run node tools/simulate.js --pets after changing one.
	No pet adds luck or hands out cash at once (Roblox would count safes as paid random items), and
	none helps you rob or fight other players.

	Big and Line are the words on the card: change them together with Boost.
	Boost:
	  Strength     free Strength levels while hauling. They count towards the same maximum.
	  Income       cash per second on top of your loot. Rebirths and passes do not multiply it.
	  LootSpeed    share of walking speed added while carrying your own loot, not stolen loot
	  LockSeconds  extra seconds on the base lock
	  StealSeconds extra seconds a thief must hold to take your loot
	Color is for the stand-in drawn until ReplicatedStorage.PetModels has been imported.
]]
local Pets = {
	SpareBoost = 30, -- minutes of 2x cash given instead if someone pays for a pet they already have
	Order = { "Hamster", "Raccoon", "Bulldog", "Pig" },
	Hamster = { Id = 3750526050, Name = "Gym Hamster", Price = 49, Big = "+8 STRENGTH", Line = "Haul safes faster", Color = Color3.fromRGB(240, 150, 70), Boost = { Strength = 8 } },
	Raccoon = { Id = 3750526266, Name = "Getaway Raccoon", Price = 79, Big = "+50% SPEED", Line = "While carrying your own loot", Color = Color3.fromRGB(135, 140, 155), Boost = { LootSpeed = 0.5 } },
	Bulldog = { Id = 3750526372, Name = "Guard Bulldog", Price = 79, Big = "+30s LOCK", Line = "Thieves take 1.5s longer", Color = Color3.fromRGB(95, 120, 165), Boost = { LockSeconds = 30, StealSeconds = 1.5 } },
	Pig = { Id = 3750526470, Name = "Piggy Banker", Price = 99, Big = "+$40/s", Line = "Even with an empty base", Color = Color3.fromRGB(255, 125, 184), Boost = { Income = 40 } },
}

if require(script.Parent.Parent.Util.TestMode) then -- a test must never open Roblox's real purchase window
	for _, id in Pets.Order do
		Pets[id].Id = 0
	end
end

return Pets
