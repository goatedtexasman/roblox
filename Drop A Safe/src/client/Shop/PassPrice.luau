-- What a pass costs this player. Roblox can charge different prices in different places, so the
-- real one is always asked for, by the player's own device.
local MarketplaceService = game:GetService("MarketplaceService")
local Config = require(game:GetService("ReplicatedStorage").Shared.Config.Passes)

local PassPrice = {}
local ROBUX = utf8.char(0xE002)
local known = {}

-- May wait. "BUY" if Roblox does not answer; asking again tries again.
function PassPrice.Text(id)
	if not known[id] then
		if Config[id].Id == 0 then
			known[id] = Config[id].Price
		else
			local ok, info = pcall(function()
				return MarketplaceService:GetProductInfo(Config[id].Id, Enum.InfoType.GamePass)
			end)
			known[id] = if ok and info then info.PriceInRobux else nil
		end
	end
	return if known[id] then ROBUX .. known[id] else "BUY"
end

return PassPrice
