-- Looks for the Frying Pan. They all hit the same. Iron is everyone's, Gold is for VIPs, the rest
-- come out of the vault. Dots are toppings on the cooking side.
local C = Color3.fromRGB
local M = Enum.Material

return {
	Iron = { Name = "Iron Pan", Color = C(70, 72, 80), Handle = C(40, 40, 45), Material = M.Metal },
	Gold = { Name = "Gold Pan", Color = C(255, 195, 45), Handle = C(120, 70, 30), Material = M.Metal },
	Pizza = { Name = "Pizza Pan", Color = C(250, 200, 90), Handle = C(165, 95, 45), Material = M.SmoothPlastic, Dots = C(205, 55, 45) },
	Ice = { Name = "Ice Pan", Color = C(150, 225, 255), Handle = C(80, 150, 215), Material = M.Ice, Dots = C(235, 250, 255) },
	Lava = { Name = "Lava Pan", Color = C(255, 95, 30), Handle = C(60, 25, 25), Material = M.CrackedLava },
	Void = { Name = "Void Pan", Color = C(150, 60, 255), Handle = C(35, 15, 60), Material = M.Neon, Dots = C(40, 10, 70) },
}
