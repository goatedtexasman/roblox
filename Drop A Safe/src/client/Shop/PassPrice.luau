-- What a pass or a vault box costs this player. Roblox can charge different prices in different places, so the
-- real one is always asked for, by the player's own device.
local MarketplaceService = game:GetService("MarketplaceService")
local Config = require(game:GetService("ReplicatedStorage").Shared.Config.Passes)

local PassPrice = {}
local ROBUX = utf8.char(0xE002)
local known = {} -- [Roblox id] = Robux

-- item is a row of Config/Passes or Config/Pets, or a box of Config/Vault. May wait. "BUY" if Roblox does not
-- answer; asking again tries again.
function PassPrice.Of(item, infoType)
	if item.Id == 0 then
		return ROBUX .. item.Price
	end
	if not known[item.Id] then
		local ok, info = pcall(function()
			return MarketplaceService:GetProductInfo(item.Id, infoType)
		end)
		known[item.Id] = if ok and info then info.PriceInRobux else nil
	end
	return if known[item.Id] then ROBUX .. known[item.Id] else "BUY"
end

function PassPrice.Text(id)
	return PassPrice.Of(Config[id], if Config[id].Kept then Enum.InfoType.Product else Enum.InfoType.GamePass)
end

return PassPrice
