-- The lifts. Each one takes you up a single floor if you have unlocked it. With the Express Lift
-- ability the one on the ground goes straight to your best floor.
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Upgrades = require(Shared.Config.Upgrades)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local map = require(script.Parent.Parent.World.Map)

local TowerService = {}

function TowerService.Init()
	for from = 0, #Tower.Heights - 1 do
		local pad = map.Tower["Lift" .. from]
		pad.LiftPrompt.Triggered:Connect(function(player)
			local unlocked = player:GetAttribute("Lift") or 1
			if unlocked < from + 1 then
				local text = if unlocked == from
					then "Unlock floor " .. (from + 1) .. " in Upgrades for " .. Format.Cash(Upgrades.Lift.Cost(from))
					else "Unlock the lower floors first"
				Remotes.Toast:FireClient(player, text, Color3.fromRGB(255, 110, 110))
				Remotes.Sound:FireClient(player, "Error")
				return
			end
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			if not root or (root.Position - pad.Position).Magnitude > 20 then
				return
			end
			local to = if from == 0 and player:GetAttribute("Express") == 1 then unlocked else from + 1
			-- Arrive across the floor from the next lift
			local arriveX = if to % 2 == 0 then -Tower.LiftOffset else Tower.LiftOffset
			local position = Vector3.new(arriveX, Tower.Heights[to] + 4, 0)
			character:PivotTo(CFrame.lookAt(position, position + Vector3.new(math.sign(arriveX), 0, 0)))
			Remotes.Sound:FireClient(player, "Lift")
		end)
	end
end

return TowerService
