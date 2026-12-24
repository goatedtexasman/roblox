-- Where the moving bits of each model in ReplicatedStorage.RigModels are, in studs from the point the game moves.
-- The numbers come from assets/models/<Id>.json. Anything without a model here is drawn as gray blocks.
return {
	helis = {
		["Old Bucket"] = {
			model = "OldBucket",
			rope = -2.3, -- height the rope leaves from
			rotor = Vector3.new(0, 4.15, 0.9),
			tailrotor = Vector3.new(0.72, 1.35, 12.7),
		},
	},
	magnets = {
		["Trash Magnet"] = { model = "TrashMagnet", rope = 4.05 },
	},
}
