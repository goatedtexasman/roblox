-- Everything that is not a list of safes, loot, floors or upgrades.
return {
	-- Movement
	WalkSpeed = 20,
	SafeSpeedMin = 0.5, -- share of WalkSpeed while hauling a safe at Strength 0
	SafeSpeedMax = 1.4, -- and at max Strength: faster than walking empty-handed
	LootSpeed = 0.8,
	StolenSpeed = 0.65,
	SprintSpeed = 1.45, -- times whatever speed you would have
	TopSpeed = 42, -- nothing goes faster than this, so nobody runs off a floor by accident
	StaminaSeconds = 3, -- of sprinting in a full meter, before upgrades
	StaminaRefill = 0.4, -- seconds of sprinting back per second of not sprinting
	StaminaNeeded = 0.5, -- least to start sprinting with

	-- Loot on the ground
	OwnerGrabSeconds = 6, -- only the dropper can grab it for this long after the reveal (Config/Reveal)
	GroundLootSeconds = 60,

	-- Bases
	StealHoldSeconds = 2.5,
	LockSeconds = 45,
	LockCooldown = 30, -- after the lock ends
	SellSeconds = 40, -- an item sells for this many seconds of its income
	NpcRestockSeconds = 60,

	-- Bonks
	BonkRadius = 6,
	BonkSeconds = 2,
	BonkImmunity = 4,
	PanRange = 8,
	PanCooldown = 0.8,

	-- Wreckage
	SmashRadius = 16,
	PropCash = 40, -- times the drop's total luck, per wrecked prop. Worth aiming for early on
	PropRespawnSeconds = 20,

	-- Server events
	LuckyEvery = 360,
	LuckySeconds = 60,
	LuckyMultiplier = 2,
	AirdropEvery = 150,

	-- Saving
	DataStoreName = "DropASafe_v1",
	AutosaveSeconds = 90,
	OfflineShare = 0.1, -- 8 hours away = 48 minutes of income, often enough for an early rebirth
	OfflineMaxHours = 8,

	-- Leaderboard
	BoardDrawSeconds = 3,
	BoardSaveSeconds = 60,
}
