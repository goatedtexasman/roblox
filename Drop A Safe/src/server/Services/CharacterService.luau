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

-- True if the player is alive and close to a part. Exploiters can trigger prompts from anywhere,
-- so every prompt checks this. The slack covers lag and fast movement.
function CharacterService.Near(player, part, reach)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return root ~= nil and humanoid ~= nil and humanoid.Health > 0
		and (root.Position - part.Position).Magnitude < reach + 8
end

return CharacterService
