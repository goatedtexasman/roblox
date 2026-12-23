-- What a player has out of the vault, on either side.
local RunService = game:GetService("RunService")
local Vault = require(script.Parent.Parent.Config.Vault)
local Passes = require(script.Parent.Passes)

local VaultState = {}

-- Is the vault for sale at all?
function VaultState.Ready()
	if RunService:IsStudio() then
		return true
	end
	for _, box in Vault.Boxes do
		if box.Price > 0 and box.Id == 0 then
			return false
		end
	end
	return true
end

function VaultState.HasPan(player, id)
	for n, box in Vault.Boxes do
		if box.Pan == id then
			return n <= (player:GetAttribute("Vault") or 0)
		end
	end
	return false
end

-- The look their Frying Pan should have
function VaultState.Pan(player)
	local chosen = player:GetAttribute("Pan")
	if chosen and chosen ~= "" and VaultState.HasPan(player, chosen) then
		return chosen
	end
	return if Passes.Has(player, "Vip") then "Gold" else "Iron"
end

return VaultState
