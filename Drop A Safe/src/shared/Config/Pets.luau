--[[
	Pets, sold on the PETS side of the shop: bought once with Robux and kept forever. Each is a known
	pet, never a random one. A player can own them all, but only one follows them at a time, so boosts
	never pile up.

	Id is a developer product id, not a game pass, because Roblox also sells passes outside the game.
	Roblox doesn't remember who owns a product, so KeptService saves it. While Id is 0 the pet is hidden
	in the live game, and free and pretend in Studio. Price only shows while Id is 0.

	Every boost is a share of what the player already has, so a pet is as useful after ten rebirths as
	in the first minute. The owner asked for that: no flat amounts that fade. Run
	node tools/simulate.js --pets after changing one.
	No pet adds luck or hands out cash at once (Roblox would count safes as paid random items), and
	none helps you rob or fight other players.

	Big and Line are the words on the card: change them together with Boost.
	Boost:
	  HaulSpeed    0.5 = 50% faster while hauling a safe, up to Game.TopSpeed
	  EmptySpeed   the same while carrying nothing
	  LootSpeed    the same while carrying your own loot, not stolen loot
	  Income       0.25 = 25% more cash per second, after rebirths and passes. Not while away.
	  IncomeLeast  what Income adds at the very least, in cash per second, so it helps from the start
	  LockTime     1 = the base lock lasts twice as long
	  StealTime    the same for how long a thief must hold to take your loot
	Color is for the stand-in drawn until ReplicatedStorage.PetModels has been imported.
]]
local Pets = {
	SpareBoost = 30, -- minutes of 2x cash given instead if someone pays for a pet they already have
	Order = { "Hamster", "Raccoon", "Bulldog", "Pig" },
	Hamster = { Id = 3750526050, Name = "Gym Hamster", Price = 49, Big = "+50% SPEED", Line = "Hauling safes. +20% empty-handed", Color = Color3.fromRGB(240, 150, 70), Boost = { HaulSpeed = 0.5, EmptySpeed = 0.2 } },
	Raccoon = { Id = 3750526266, Name = "Getaway Raccoon", Price = 79, Big = "+60% SPEED", Line = "While carrying your own loot", Color = Color3.fromRGB(135, 140, 155), Boost = { LootSpeed = 0.6 } },
	Bulldog = { Id = 3750526372, Name = "Guard Bulldog", Price = 79, Big = "2x LOCK TIME", Line = "Thieves take twice as long", Color = Color3.fromRGB(95, 120, 165), Boost = { LockTime = 1, StealTime = 1 } },
	Pig = { Id = 3750526470, Name = "Piggy Banker", Price = 99, Big = "+25% CASH", Line = "At least $40 every second", Color = Color3.fromRGB(255, 125, 184), Boost = { Income = 0.25, IncomeLeast = 40 } },
}

if require(script.Parent.Parent.Util.TestMode) then -- a test must never open Roblox's real purchase window
	for _, id in Pets.Order do
		Pets[id].Id = 0
	end
end

return Pets
