-- Puts character parts in a collision group that safes pass through (bonks are scripted).
local PhysicsService = game:GetService("PhysicsService")

local CharacterService = {}

function CharacterService.Init()
	PhysicsService:RegisterCollisionGroup("Characters")
	PhysicsService:RegisterCollisionGroup("Safes")
	PhysicsService:CollisionGroupSetCollidable("Characters", "Safes", false)
	PhysicsService:CollisionGroupSetCollidable("Safes", "Safes", false)
end

function CharacterService.PlayerAdded(player)
	local function setup(character)
		local function apply(instance)
			if instance:IsA("BasePart") then
				instance.CollisionGroup = "Characters"
			end
		end
		for _, instance in character:GetDescendants() do
			apply(instance)
		end
		character.DescendantAdded:Connect(apply)
	end
	player.CharacterAdded:Connect(setup)
	if player.Character then
		setup(player.Character)
	end
end

return CharacterService
