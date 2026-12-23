-- The Zip Home ability: straight back to your base, with your loot if you carry any.
-- Not with a safe, and not with something stolen, or nobody could chase a thief.
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local PlotService = require(script.Parent.PlotService)

local ZipService = {}

function ZipService.Use(player)
	local now = workspace:GetServerTimeNow()
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	local item = CarryService.Get(player)
	if player:GetAttribute("Zip") ~= 1 or now < (player:GetAttribute("ZipReadyAt") or 0) then
		return
	end
	if not humanoid or humanoid.Health <= 0 or CarryService.IsBlocked(player) or (item and (item.Kind == "Safe" or item.Stolen)) then
		return
	end
	player:SetAttribute("ZipReadyAt", now + Upgrades.Zip.Cooldown)
	PlotService.SendHome(player)
	Remotes.Sound:FireClient(player, "Lift")
end

function ZipService.Init()
	Remotes.UseAbility.OnServerEvent:Connect(function(player, id)
		if id == "Zip" then
			ZipService.Use(player)
		end
	end)
end

return ZipService
