-- Every number that changes how the game feels
return {
	-- Flying
	Cruise = 55, -- helicopter height
	TopSpeed = 48, -- the starter helicopter is slow on purpose
	Acceleration = 60,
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
	Yards = { -155, -93, -31, 31, 93, 155 }, -- x of each yard
	YardZ = 200,

	-- The airfield behind the yards
	WalkSpeed = 24,
	TalkRange = 16,
	People = { -- x, z
		uncle = { 0, 245 },
		mechanic = { -50, 255 },
		mags = { 50, 255 },
		painter = { 100, 255 },
	},
}
