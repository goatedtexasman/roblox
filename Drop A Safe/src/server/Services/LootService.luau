--[[
	Loot lying on the ground. Whoever dropped the safe gets it to themselves for a few
	seconds, then anyone can grab it. After a smash those seconds start once the reveal is over.
	Ground models carry attributes OwnerId, FreeAt and RevealAt (server time) and LootId for the client.
]]
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local LootConfig = require(Shared.Config.Loot)
local Reveal = require(Shared.Config.Reveal)
local Models = require(Shared.Util.Models)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local CharacterService = require(script.Parent.CharacterService)
local map = require(script.Parent.Parent.World.Map)

local LootService = {}

-- Highest walkable ground under a point, so loot never ends up inside a wall or on a prop
function LootService.GroundPoint(position)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { map.Ground }
	local flat = Vector3.new(math.clamp(position.X, -300, 300), 0, math.clamp(position.Z, -300, 300))
	local hit = workspace:Raycast(flat + Vector3.new(0, 30, 0), Vector3.new(0, -60, 0), params)
	return if hit then hit.Position else flat
end

-- owner gets it to themselves first, and every screen keeps it a mystery until RevealAt.
-- droppedBy is who had it knocked out of their hands.
function LootService.Spawn(item, position, owner, droppedBy)
	local model = Models.Loot(item)
	local freeAt = workspace:GetServerTimeNow()
	if owner then
		local times = Reveal.Times(item.Rarity)
		local revealAt = freeAt + times.Roll + times.Launch
		model:SetAttribute("RevealAt", revealAt)
		freeAt = revealAt + times.Hold + Game.OwnerGrabSeconds
	end
	model:SetAttribute("LootId", item.Id)
	model:SetAttribute("OwnerId", owner and owner.UserId)
	model:SetAttribute("FreeAt", freeAt)
	model:SetAttribute("DroppedBy", droppedBy and droppedBy.UserId)
	model.PrimaryPart.Anchored = true
	model:PivotTo(CFrame.new(LootService.GroundPoint(position) + Vector3.new(0, 2.6, 0)))
	Models.LootLabel(model, item)

	local beam = Instance.new("Part")
	beam.Name = "Beam"
	beam.Anchored = true
	beam.CanCollide, beam.CanQuery, beam.CanTouch, beam.CastShadow = false, false, false, false
	beam.Material = Enum.Material.Neon
	beam.Color = LootConfig.RarityById[item.Rarity].Color
	beam.Transparency = 0.55
	beam.Size = Vector3.new(1.2, 120, 1.2)
	beam.Position = model.PrimaryPart.Position + Vector3.new(0, 60, 0)
	beam.Parent = model

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "GrabPrompt"
	prompt.ActionText = "Grab"
	prompt.ObjectText = item.Name
	prompt.MaxActivationDistance = 11
	prompt.RequiresLineOfSight = false
	prompt.Parent = model.PrimaryPart
	prompt.Triggered:Connect(function(player)
		if not model.Parent or not CharacterService.Near(player, model.PrimaryPart, prompt.MaxActivationDistance) then
			return
		end
		if owner and owner.Parent and player ~= owner and workspace:GetServerTimeNow() < freeAt then
			Remotes.Toast:FireClient(player, "That's " .. owner.DisplayName .. "'s for a few seconds", Color3.fromRGB(255, 120, 120))
			Remotes.Sound:FireClient(player, "Error")
			return
		end
		if CarryService.Get(player) then
			Remotes.Toast:FireClient(player, "Hands full", Color3.fromRGB(255, 120, 120))
			Remotes.Sound:FireClient(player, "Error")
			return
		end
		if LootService.Give(player, item) then
			model:Destroy()
		end
	end)
	model.Parent = workspace.GroundLoot
	task.delay(Game.GroundLootSeconds, function()
		model:Destroy()
	end)
	return model
end

-- Removes a player's unclaimed loot, so a rebirth can't be cheated by leaving something on the ground
function LootService.ClearOwned(player)
	for _, model in workspace.GroundLoot:GetChildren() do
		if model:GetAttribute("OwnerId") == player.UserId or model:GetAttribute("DroppedBy") == player.UserId then
			model:Destroy()
		end
	end
end

-- Puts fresh loot in a player's hands. Knocked loose, it lands on the ground for anyone.
function LootService.Give(player, item)
	return CarryService.Give(player, {
		Kind = "Loot", Id = item.Id, Name = item.Name, Model = Models.Loot(item), Item = item,
		OnDrop = function(position, dropper)
			LootService.Spawn(item, position, nil, dropper)
		end,
	})
end

return LootService
