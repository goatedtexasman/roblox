-- The solid shapes hidden inside the Blender pieces. Made by assets/map/assemble.py from the hull()
-- lines in assets/map/pieces, so change them there.
local V, H = Vector3.new, Color3.fromHex

return {
	BaseRed = {
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(31, 9, -23), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(31, 9, 0), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(31, 9, 23), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(-31, 9, -23), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(-31, 9, 0), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.2, 18, 3.2), At = V(-31, 9, 23), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "box", Size = V(8, 2.5, 2.6), At = V(24, 0.25, -25.6), Turn = 0, Color = H("B4743C") },
		{ Kind = "box", Size = V(8, 2.5, 2.6), At = V(-24, 0.25, -25.6), Turn = 0, Color = H("B4743C") },
	},
	CandyDecorA = {
		{ Kind = "cyl", Size = V(1.6, 8, 1.6), At = V(0, 4, 0), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "box", Size = V(6, 6, 1.4), At = V(0, 8.6, 0), Turn = 0, Color = H("FF3D8B") },
		{ Kind = "ball", Size = V(2.6, 2.6, 2.6), At = V(-1.9, 0.4, -1.1), Turn = 0, Color = H("4FC95A") },
	},
	CandyDecorB = {
		{ Kind = "cyl", Size = V(5.4, 3.4, 5.4), At = V(0, 1.7, 0), Turn = 0, Color = H("22B8A8") },
		{ Kind = "cyl", Size = V(4.4, 3, 4.4), At = V(0, 4.9, 0), Turn = 0, Color = H("FF7DB8") },
	},
	CarBlue = {
		{ Kind = "box", Size = V(5.9, 2.6, 11.8), At = V(0, 1.9, 0), Turn = 0, Color = H("3B82F6") },
		{ Kind = "box", Size = V(4.4, 2.4, 5.2), At = V(0, 4.4, 1), Turn = 0, Color = H("8AD3FF") },
	},
	CarPurple = {
		{ Kind = "box", Size = V(5.9, 2.6, 11.8), At = V(0, 1.9, 0), Turn = 0, Color = H("9B4DF0") },
		{ Kind = "box", Size = V(4.4, 2.4, 5.2), At = V(0, 4.4, 1), Turn = 0, Color = H("8AD3FF") },
	},
	CarRed = {
		{ Kind = "box", Size = V(5.9, 2.6, 11.8), At = V(0, 1.9, 0), Turn = 0, Color = H("E8383D") },
		{ Kind = "box", Size = V(4.4, 2.4, 5.2), At = V(0, 4.4, 1), Turn = 0, Color = H("8AD3FF") },
	},
	CloudA = {
		{ Kind = "ball", Size = V(34.3333, 34.3333, 34.3333), At = V(0, 1, 0), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(26.3333, 26.3333, 26.3333), At = V(19, -4, 1), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(28.3333, 28.3333, 28.3333), At = V(-20, -3, -1), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(16, 16, 16), At = V(33, -8, -2), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(14.6667, 14.6667, 14.6667), At = V(-34, -8, 1), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(21.6667, 21.6667, 21.6667), At = V(-9, 5, -5), Turn = 0, Color = H("FAFAFF"), Ghost = true },
	},
	CloudB = {
		{ Kind = "ball", Size = V(35, 35, 35), At = V(-4, -5, 0), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(23.6667, 23.6667, 23.6667), At = V(20, 5, 0), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(11.3333, 11.3333, 11.3333), At = V(34.5, 2.5, 0), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(24.3333, 24.3333, 24.3333), At = V(-22, -2, 1), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(14, 14, 14), At = V(-34, 4, 0), Turn = 0, Color = H("FAFAFF"), Ghost = true },
		{ Kind = "ball", Size = V(22, 22, 22), At = V(-6, 0, -2), Turn = 0, Color = H("FAFAFF"), Ghost = true },
	},
	CoreSign = {
		{ Kind = "box", Size = V(10, 9.4, 0.5), At = V(0, 1.1, 0), Turn = 0, Color = H("1D2A5E"), Ghost = true },
	},
	IceCreamVan = {
		{ Kind = "box", Size = V(6.3, 3, 11.6), At = V(0, 2, 0), Turn = 0, Color = H("FF7DB8") },
		{ Kind = "box", Size = V(6, 3, 9.2), At = V(0, 5, 0.8), Turn = 0, Color = H("FFF0D2") },
		{ Kind = "cyl", Size = V(3, 3.6, 3), At = V(0, 8.2, 0.4), Turn = 0, Color = H("D9964A") },
		{ Kind = "ball", Size = V(4, 4, 4), At = V(0, 10.9, -0.1), Turn = 0, Color = H("FF7DB8") },
	},
	IceDecorA = {
		{ Kind = "cyl", Size = V(4.8, 10, 4.8), At = V(0, 5, 0), Turn = 0, Color = H("FAFAFF") },
		{ Kind = "cyl", Size = V(3.4, 2.6, 3.4), At = V(0, 11, 0), Turn = 0, Color = H("E8383D") },
	},
	IceDecorB = {
		{ Kind = "box", Size = V(4.8, 4, 4), At = V(0, 2, 1), Turn = 0, Color = H("3B82F6") },
		{ Kind = "cyl", Size = V(3, 6, 3), At = V(0, 7, -1), Turn = 0, Color = H("1D2A5E") },
	},
	LiftGate = {
		{ Kind = "box", Size = V(2.4, 14.5, 2.4), At = V(7, 7.25, 0), Turn = 0, Color = H("1D2A5E") },
		{ Kind = "box", Size = V(2.4, 14.5, 2.4), At = V(-7, 7.25, 0), Turn = 0, Color = H("1D2A5E") },
		{ Kind = "box", Size = V(18, 6, 2.4), At = V(0, 17.2, 0), Turn = 0, Color = H("FFC42B") },
		{ Kind = "box", Size = V(4, 5.6, 1.8), At = V(0, 23, 0), Turn = 0, Color = H("4FC95A"), Ghost = true },
	},
	LiftPad = {
		{ Kind = "box", Size = V(10.6, 0.5, 0.8), At = V(0, 0.25, -4.9), Turn = 0, Color = H("2F3342"), Ghost = true },
		{ Kind = "box", Size = V(0.8, 0.5, 9), At = V(4.9, 0.25, 0), Turn = 0, Color = H("2F3342"), Ghost = true },
		{ Kind = "box", Size = V(10.6, 0.5, 0.8), At = V(0, 0.25, 4.9), Turn = 0, Color = H("2F3342"), Ghost = true },
		{ Kind = "box", Size = V(0.8, 0.5, 9), At = V(-4.9, 0.25, 0), Turn = 0, Color = H("2F3342"), Ghost = true },
	},
	LuckBoard = {
		{ Kind = "box", Size = V(33, 13, 0.8), At = V(0, 0, 0.1), Turn = 0, Color = H("1D2A5E"), Ghost = true },
	},
	Taxi = {
		{ Kind = "box", Size = V(5.8, 2.8, 11.8), At = V(0, 2, 0), Turn = 0, Color = H("FFDC3C") },
		{ Kind = "box", Size = V(4.9, 2.6, 7.2), At = V(0, 4.65, 1), Turn = 0, Color = H("1D2A5E") },
		{ Kind = "box", Size = V(3.2, 1.3, 4.4), At = V(0, 6.6, 1.1), Turn = 0, Color = H("A8662E") },
	},
	TitleSign = {
		{ Kind = "box", Size = V(48, 16, 1), At = V(0, 0, 0.1), Turn = 0, Color = H("E8383D"), Ghost = true },
	},
	VolcanoDecorA = {
		{ Kind = "cyl", Size = V(6.4, 4, 6.4), At = V(0, 2, 0), Turn = 0, Color = H("7E4A2A") },
		{ Kind = "cyl", Size = V(4.4, 4.6, 4.4), At = V(0, 6.3, 0), Turn = 0, Color = H("7E4A2A") },
	},
}
