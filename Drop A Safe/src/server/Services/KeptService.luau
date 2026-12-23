--[[
	Things bought once with Robux and kept forever, sold only inside the game. They are developer
	products, because Roblox also sells game passes outside it. Roblox doesn't remember who owns a
	product, so the save does.

	  KeptService.Sell(key, { Item = row, StandIn = -101, Spare = minutes, Given = function(player) })   call in Init
	  KeptService.Buy(player, key)   opens Roblox's purchase window, unless they own it

	key: the saved field, true once bought. It must be in DataService's newData and MIRRORED.
	Item: a config row with Id and Name. While Id is 0, buying is free and pretend in Studio, and off in the live game.
	StandIn: the product number for made-up receipts in tests while Id is 0. The vault has -2 to -9.
	Spare: minutes of 2x cash for paying twice.
	Given: called once, when it becomes theirs. No waiting inside.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Remotes = require(game:GetService("ReplicatedStorage").Shared.Remotes)
local DataService = require(script.Parent.DataService)
local ProductService = require(script.Parent.ProductService)
local VaultService = require(script.Parent.VaultService)

local KeptService = {}
local GOLD = Color3.fromRGB(255, 220, 90)
local RED = Color3.fromRGB(255, 110, 110)
local sold = {} -- [key] = what Sell was given
local paid = setmetatable({}, { __mode = "k" }) -- [player] = { [key] = true } from paying until it arrives

function KeptService.Owns(player, key)
	local data = DataService.Get(player)
	return data ~= nil and data[key] == true
end

-- It was paid for. The buy button is gone once it is owned, but a cheater, or a purchase finishing
-- on another device, can still pay twice.
local function bought(player, key)
	if not DataService.Get(player) then
		return false
	end
	if paid[player] then
		paid[player][key] = nil
	end
	local sale = sold[key]
	if KeptService.Owns(player, key) then
		VaultService.AddBoost(player, sale.Spare)
		return true
	end
	DataService.Set(player, key, true)
	Remotes.Toast:FireClient(player, sale.Item.Name .. " is yours", GOLD)
	sale.Given(player)
	return true
end

function KeptService.Sell(key, sale)
	sold[key] = sale
	local id = sale.Item.Id
	local product = if id ~= 0 then id elseif RunService:IsStudio() then sale.StandIn else nil
	if product then
		ProductService.Register(product, function(player)
			return bought(player, key)
		end)
	end
end

function KeptService.Buy(player, key)
	local sale = sold[key]
	if not sale or not DataService.Get(player) or KeptService.Owns(player, key) then
		return
	end
	if sale.Item.Id == 0 then
		if RunService:IsStudio() then
			bought(player, key)
		end
	elseif not DataService.CanSave(player) then
		Remotes.Toast:FireClient(player, "Your save didn't load, so rejoin before you buy", RED)
	elseif paid[player] and paid[player][key] then
		Remotes.Toast:FireClient(player, "Already paid, it's on its way", GOLD)
	else
		MarketplaceService:PromptProductPurchase(player, sale.Item.Id)
	end
end

function KeptService.Init()
	-- Cheaters can fake this event, but it only stops their own second purchase. The receipt gives the item.
	MarketplaceService.PromptProductPurchaseFinished:Connect(function(userId, product, isPurchased)
		local player = Players:GetPlayerByUserId(userId)
		for key, sale in sold do
			if player and isPurchased and sale.Item.Id == product and not KeptService.Owns(player, key) then
				paid[player] = paid[player] or {}
				paid[player][key] = true
			end
		end
	end)
end

return KeptService
