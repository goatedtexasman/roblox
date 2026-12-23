--[[
	Pets, sold as game passes on the PETS side of the shop. Each is a known pet, never a random one.
	A player can own them all, but only one follows them at a time, so boosts never pile up.

	Id is the game pass id. While it is 0 the pet is hidden in the live game, and free and pretend in
	Studio. Price only shows while Id is 0. Config/Passes reads this list too and calls each one
	"Pet_<key>".

	Every boost is a fixed amount, not a multiplier: a real help before the first rebirth, a small one
	later. Keep it that way, and run node tools/simulate.js --pets after changing one.
	No pet adds luck or hands out cash at once (Roblox would count safes as paid random items), and
	none helps you rob or fight other players.

	Boost:
	  Strength     free Strength levels while hauling. They count towards the same maximum.
	  Income       cash per second on top of your loot. Rebirths and passes do not multiply it.
	  LootSpeed    share of walking speed added while carrying your own loot, not stolen loot
	  LockSeconds  extra seconds on the base lock
	  StealSeconds extra seconds a thief must hold to take your loot
	Color is for the stand-in drawn until ReplicatedStorage.PetModels has been imported.
]]
return {
	Order = { "Hamster", "Raccoon", "Bulldog", "Pig" },
	Hamster = { Id = 0, Name = "Gym Hamster", Price = 49, Line = "Haul safes faster", Color = Color3.fromRGB(240, 150, 70), Boost = { Strength = 8 } },
	Raccoon = { Id = 0, Name = "Getaway Raccoon", Price = 79, Line = "Run your loot home", Color = Color3.fromRGB(135, 140, 155), Boost = { LootSpeed = 0.5 } },
	Bulldog = { Id = 0, Name = "Guard Bulldog", Price = 79, Line = "Longer lock, slower thieves", Color = Color3.fromRGB(95, 120, 165), Boost = { LockSeconds = 30, StealSeconds = 1.5 } },
	Pig = { Id = 0, Name = "Piggy Banker", Price = 99, Line = "+$40 every second", Color = Color3.fromRGB(255, 125, 184), Boost = { Income = 40 } },
}
