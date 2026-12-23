--[[
	Developer products: things bought with Robux that can be bought again. The one place that sets
	MarketplaceService.ProcessReceipt, which can only be done once per game.

	  ProductService.Register(productId, grant)   grant(player) returns true when it is given. No waiting inside.

	Roblox repeats a receipt until it hears PurchaseGranted, so each one is noted in the player's save
	next to what it gave, and only confirmed once that save has gone through. Paid once, given once.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local DataService = require(script.Parent.DataService)

local ProductService = {}
local grants = {}
local LOAD_WAIT = 40 -- receipts can arrive before the save has loaded
local KEEP = 100 -- receipts remembered per player

function ProductService.Register(productId, grant)
	assert(not grants[productId], "Two things use product " .. productId)
	grants[productId] = grant
end

function ProductService.Process(receipt)
	local later = Enum.ProductPurchaseDecision.NotProcessedYet
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	local stop = os.clock() + LOAD_WAIT
	while player and player.Parent and not DataService.Get(player) and os.clock() < stop do
		task.wait(0.2)
	end
	local data = player and DataService.Get(player)
	if not data or not DataService.CanSave(player) then
		return later -- Roblox asks again when they rejoin
	end
	if not table.find(data.Receipts, receipt.PurchaseId) then
		local grant = grants[receipt.ProductId]
		if not grant then
			warn("[ProductService] Nothing registered for product", receipt.ProductId)
			return later
		end
		local ok, result = pcall(grant, player)
		if not ok or result ~= true then
			warn("[ProductService] Could not give product", receipt.ProductId, result)
			return later
		end
		table.insert(data.Receipts, receipt.PurchaseId)
		if #data.Receipts > KEEP then
			table.remove(data.Receipts, 1)
		end
	end
	return if DataService.SaveNow(player) then Enum.ProductPurchaseDecision.PurchaseGranted else later
end

function ProductService.Start()
	-- After every Init, so everything sold is registered by now
	MarketplaceService.ProcessReceipt = ProductService.Process
end

return ProductService
