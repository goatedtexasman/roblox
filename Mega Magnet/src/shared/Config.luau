-- Every number that changes how the game feels
return {
	-- Flying
	Cruise = 55, -- helicopter height
	TopSpeed = 55,
	Acceleration = 70,
	Response = 3, -- how quickly the helicopter reaches the speed you ask for
	MassHandling = 120, -- haul mass that halves acceleration
	MassSpeed = 300, -- haul mass that halves top speed

	-- Swinging
	RopeShort = 22,
	RopeLong = 52,
	RopeSpeed = 40,
	Gravity = 110,
	Damping = 0.5,

	-- Haul
	BonusPerItem = 0.15, -- each extra item adds this to the multiplier
	CrashSpeed = 18, -- hitting a building faster than this knocks pieces off
	CrashLoses = 0.25, -- share of the haul lost in a crash
	OwnerSeconds = 15, -- fallen pieces stay yours this long
	LooseSeconds = 30,
	Respawn = 20,

	-- Map
	HalfSize = 260,
	YardRadius = 26,
	Yards = { -200, -120, -40, 40, 120, 200 }, -- x of each yard
	YardZ = 200,
}
