--[[
	What a player is holding over their head: a safe or a piece of loot, one at a time.
	Give(player, item) with item = {
		Kind = "Safe" | "Loot", Name, Model,
		Stolen = bool?,                     -- slower
		OnDrop = function(position, player) -- called when it is knocked loose, on death or on leave
	}
	Client-visible attributes on the player: Carrying ("Safe" / "Loot" / nil), CarryName, CarryId.
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)

local CarryService = {}
local carrying = {}
local ready = {} -- players who finished loading and have not left
local blockedUntil = setmetatable({}, { __mode = "k" })

function CarryService.Get(player)
	return carrying[player]
end

-- Hands stay empty for a while, so a bonked player can't grab their loot straight back
function CarryService.Block(player, seconds)
	blockedUntil[player] = os.clock() + seconds
end

function CarryService.IsBlocked(player)
	return os.clock() < (blockedUntil[player] or 0)
end

function CarryService.UpdateSpeed(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	local item = carrying[player]
	local factor = 1
	if item and item.Kind == "Safe" then
		local share = (player:GetAttribute("Strength") or 0) / Upgrades.Strength.Max
		factor = Game.SafeSpeedMin + (Game.SafeSpeedMax - Game.SafeSpeedMin) * share
	elseif item then
		factor = if item.Stolen then Game.StolenSpeed else Game.LootSpeed
	end
	humanoid.WalkSpeed = Game.WalkSpeed * factor
end

local function mirror(player)
	local item = carrying[player]
	player:SetAttribute("CarryStolen", item and item.Stolen) -- before Carrying, which clients listen to
	player:SetAttribute("Carrying", item and item.Kind)
	player:SetAttribute("CarryName", item and item.Name)
	player:SetAttribute("CarryId", item and item.Id)
	CarryService.UpdateSpeed(player)
end

-- How far above the middle of the body raised hands reach. Avatars come in all sizes, and arms
-- held straight up (client AnimationController) end just above the top of the head.
local function handHeight(character, root)
	local head = character:FindFirstChild("Head")
	return if head then root.CFrame:PointToObjectSpace(head.Position).Y + head.Size.Y / 2 + 0.35 else 2.4
end

function CarryService.Give(player, item)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not ready[player] or CarryService.IsBlocked(player) or carrying[player] or not root or not humanoid or humanoid.Health <= 0 then
		return false
	end
	carrying[player] = item
	local primary = item.Model.PrimaryPart
	primary.Anchored = false
	primary.CanCollide = false
	primary.Massless = true
	item.Model:PivotTo(root.CFrame * CFrame.new(0, handHeight(character, root) + (if item.Kind == "Safe" then 2.8 else 1.8), 0))
	local weld = Instance.new("WeldConstraint")
	weld.Name = "CarryWeld"
	weld.Part0, weld.Part1 = root, primary
	weld.Parent = primary
	item.Model.Parent = character
	humanoid:UnequipTools()
	mirror(player)
	return true
end

-- Takes the item out of the player's hands without calling OnDrop. The caller owns item.Model.
function CarryService.Take(player)
	local item = carrying[player]
	if not item then
		return nil
	end
	carrying[player] = nil
	local weld = item.Model.PrimaryPart and item.Model.PrimaryPart:FindFirstChild("CarryWeld")
	if weld then
		weld:Destroy()
	end
	mirror(player)
	return item
end

-- Knocks the item loose
function CarryService.Drop(player)
	local item = carrying[player]
	if not item then
		return
	end
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local position = if root then root.Position else Vector3.new(0, 5, 100)
	item = CarryService.Take(player)
	item.Model:Destroy()
	item.OnDrop(position, player)
end

function CarryService.PlayerAdded(player)
	ready[player] = true
	local function setup(character)
		local humanoid = character:WaitForChild("Humanoid", 10)
		if not humanoid then
			return
		end
		humanoid.Died:Connect(function()
			CarryService.Drop(player)
		end)
		CarryService.UpdateSpeed(player)
	end
	player.CharacterAdded:Connect(setup)
	player.CharacterRemoving:Connect(function()
		CarryService.Drop(player)
	end)
	player:GetAttributeChangedSignal("Strength"):Connect(function()
		CarryService.UpdateSpeed(player)
	end)
	if player.Character then
		task.spawn(setup, player.Character)
	end
end

function CarryService.PlayerRemoving(player)
	ready[player] = nil
	CarryService.Drop(player)
	carrying[player] = nil
end

return CarryService
