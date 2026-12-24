-- Safes you can haul up the tower, cheapest first. Luck multiplies the loot roll.
-- Rebirths = how many rebirths a safe needs; those come last and stand in their own row in the yard.
-- Model = whose Blender model a safe borrows, tinted to its own colour.
return {
	{ Id = "Rusty", Name = "Rusty Safe", Cost = 0, Luck = 1, Color = Color3.fromRGB(150, 95, 65), Trim = Color3.fromRGB(95, 60, 45), Material = Enum.Material.CorrodedMetal },
	{ Id = "Steel", Name = "Steel Safe", Cost = 100, Luck = 3, Color = Color3.fromRGB(125, 140, 155), Trim = Color3.fromRGB(70, 80, 95), Material = Enum.Material.Metal },
	{ Id = "Gold", Name = "Gold Safe", Cost = 6_000, Luck = 8, Color = Color3.fromRGB(255, 195, 45), Trim = Color3.fromRGB(190, 120, 20), Material = Enum.Material.Metal },
	{ Id = "Diamond", Name = "Diamond Safe", Cost = 48_000, Luck = 20, Color = Color3.fromRGB(110, 225, 255), Trim = Color3.fromRGB(45, 140, 210), Material = Enum.Material.Glass },
	{ Id = "Lava", Name = "Lava Safe", Cost = 150_000, Luck = 50, Color = Color3.fromRGB(255, 90, 30), Trim = Color3.fromRGB(60, 25, 25), Material = Enum.Material.CrackedLava },
	{ Id = "Void", Name = "Void Safe", Cost = 375_000, Luck = 125, Color = Color3.fromRGB(95, 30, 170), Trim = Color3.fromRGB(230, 110, 255), Material = Enum.Material.Neon },
	{ Id = "Emerald", Name = "Emerald Safe", Cost = 600_000, Luck = 220, Rebirths = 1, Model = "Diamond", Color = Color3.fromRGB(40, 220, 130), Trim = Color3.fromRGB(15, 120, 75), Material = Enum.Material.Glass },
	{ Id = "Galaxy", Name = "Galaxy Safe", Cost = 4_000_000, Luck = 500, Rebirths = 5, Model = "Void", Color = Color3.fromRGB(60, 80, 235), Trim = Color3.fromRGB(150, 210, 255), Material = Enum.Material.Neon },
	{ Id = "Royal", Name = "Royal Safe", Cost = 60_000_000, Luck = 1_500, Rebirths = 10, Model = "Gold", Color = Color3.fromRGB(235, 40, 90), Trim = Color3.fromRGB(255, 210, 80), Material = Enum.Material.Neon },
}
