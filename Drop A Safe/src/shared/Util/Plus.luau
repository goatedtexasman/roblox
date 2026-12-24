--[[
	Who has the Roblox Plus perks, on either side. The server's PlusService keeps the attribute "Plus":
	true or false, and "PlusSafe": false where the daily safe is swapped for 2x cash (its loot is
	random and comes with something paid, so Roblox's rules on paid random items apply).
]]
local Config = require(script.Parent.Parent.Config.Plus)
local Safes = require(script.Parent.Parent.Config.Safes)

local Plus = {}

function Plus.Has(player)
	return player ~= nil and player:GetAttribute("Plus") == true
end

function Plus.IncomeMultiplier(player)
	return if Plus.Has(player) then Config.IncomeMultiplier else 1
end

-- Days are the same for everyone and change at midnight UTC
function Plus.Today()
	return math.floor(workspace:GetServerTimeNow() / 86400)
end

function Plus.CanClaim(player)
	return Plus.Has(player) and (player:GetAttribute("PlusDay") or 0) < Plus.Today()
end

-- Today's free safe: the best one they could buy right now, but never the Rusty one, which is free anyway
function Plus.DailySafe(player)
	local best = 2
	for i, tier in Safes do
		if (player:GetAttribute("Cash") or 0) >= tier.Cost and (player:GetAttribute("Rebirths") or 0) >= (tier.Rebirths or 0) then
			best = math.max(best, i)
		end
	end
	return Safes[best]
end

return Plus
