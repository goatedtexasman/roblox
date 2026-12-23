--[[
	Pets, bought with Robux in the shop. Each is a known pet, never a random one. A player can own
	them all, but only one follows them at a time, so boosts never pile up.

	Every boost is a fixed amount, not a multiplier: a big help in the first half hour, a small one
	later. Keep it that way, and run node tools/simulate.js --pets after changing one.
	No pet adds luck, and none helps you rob or fight other players.

	Boosts:
	  Strength     free Strength levels while hauling. They count towards the same maximum.
	  Income       cash per second on top of your loot. Rebirths do not multiply it.
	  LootSpeed    share of walking speed added while carrying your own loot, not stolen loot
	  LockSeconds  extra seconds on the base lock
	  StealSeconds extra seconds a thief must hold to take your loot
	Price is only a suggestion to show in Studio. The real price is set on the pass itself.
]]
return {
	{ Id = "Hamster", Name = "Gym Hamster", Line = "Haul safes faster", Price = 49, Color = Color3.fromRGB(240, 150, 70), Boost = { Strength = 5 } },
	{ Id = "Raccoon", Name = "Getaway Raccoon", Line = "Run your loot home", Price = 79, Color = Color3.fromRGB(135, 140, 155), Boost = { LootSpeed = 0.25 } },
	{ Id = "Bulldog", Name = "Guard Bulldog", Line = "Longer lock, slower thieves", Price = 79, Color = Color3.fromRGB(95, 120, 165), Boost = { LockSeconds = 30, StealSeconds = 1.5 } },
	{ Id = "Pig", Name = "Piggy Banker", Line = "+$10 every second", Price = 99, Color = Color3.fromRGB(255, 125, 184), Boost = { Income = 10 } },
}
