-- Flattening and knocking players over. Whatever they carry is dropped.
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)

local StunService = {}
local immuneUntil = setmetatable({}, { __mode = "k" })

-- squash = true turns the player into a pancake (a safe landed on them)
function StunService.Bonk(player, velocity, squash)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or os.clock() < (immuneUntil[player] or 0) then
		return false
	end
	immuneUntil[player] = os.clock() + Game.BonkImmunity
	CarryService.Drop(player)
	CarryService.Block(player, Game.BonkSeconds)
	Remotes.Bonked:FireClient(player, velocity, Game.BonkSeconds)
	if squash then
		Remotes.Sound:FireAllClients("Flatten", character:GetPivot().Position)
	end
	local height = squash and humanoid:FindFirstChild("BodyHeightScale")
	if height then
		local original = height.Value
		height.Value = original * 0.25
		task.delay(Game.BonkSeconds, function()
			height.Value = original
		end)
	end
	return true
end

return StunService
