--[[
	Pets: selling them, and which one follows each player.
	Saved: Pet_<id> = true once bought, PetChoice = the pet the player wants out, "" for none.
	The Pet attribute is the one that is out. Util/Pets reads it for the boosts, and the client's
	PetController draws it.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Pets)
local Pets = require(Shared.Util.Pets)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local ProductService = require(script.Parent.ProductService)
local VaultService = require(script.Parent.VaultService)
local CarryService = require(script.Parent.CarryService)
local PlotService = require(script.Parent.PlotService)

local PetService = {}
local GOLD = Color3.fromRGB(255, 220, 90)
local RED = Color3.fromRGB(255, 110, 110)
local paid = setmetatable({}, { __mode = "k" }) -- [player] = { [id] = true } from paying until the pet arrives

local function isPet(id)
	return type(id) == "string" and table.find(Config.Order, id) ~= nil
end

local function update(player)
	local choice = DataService.Get(player).PetChoice
	local pet = if isPet(choice) and Pets.State(player, choice) == "Owned" then choice else nil
	if player:GetAttribute("Pet") ~= pet then
		player:SetAttribute("Pet", pet)
		CarryService.UpdateSpeed(player)
		PlotService.RefreshPet(player)
	end
end

-- id = "" sends the pet away
function PetService.Choose(player, id)
	if DataService.Get(player) and (id == "" or (isPet(id) and Pets.State(player, id) == "Owned")) then
		DataService.Set(player, "PetChoice", id)
		update(player)
	end
end

-- The pet was paid for. The buy button is gone once it is owned, but a cheater, or a purchase
-- finishing on another device, can still pay twice.
local function bought(player, id)
	if not DataService.Get(player) then
		return false
	end
	if paid[player] then
		paid[player][id] = nil
	end
	if Pets.State(player, id) == "Owned" then
		VaultService.AddBoost(player, Config.SpareBoost)
		return true
	end
	DataService.Set(player, Pets.Attribute(id), true)
	Remotes.Toast:FireClient(player, Config[id].Name .. " is yours", GOLD)
	PetService.Choose(player, id) -- a new pet comes out at once
	return true
end

function PetService.Buy(player, id)
	if not isPet(id) or not DataService.Get(player) or Pets.State(player, id) ~= "ForSale" then
		return
	end
	if Config[id].Id == 0 then -- only for sale in Studio
		bought(player, id)
	elseif not DataService.CanSave(player) then
		Remotes.Toast:FireClient(player, "Your save didn't load, so rejoin before you buy", RED)
	elseif paid[player] and paid[player][id] then
		Remotes.Toast:FireClient(player, "Already paid, your pet is on its way", GOLD)
	else
		MarketplaceService:PromptProductPurchase(player, Config[id].Id)
	end
end

function PetService.PlayerAdded(player)
	update(player)
end

function PetService.Init()
	for n, id in Config.Order do
		-- Without an id: a stand-in number, so tests can send a made-up receipt. The vault has -2 to -9.
		local product = if Config[id].Id ~= 0 then Config[id].Id elseif RunService:IsStudio() then -100 - n else nil
		if product then
			ProductService.Register(product, function(player)
				return bought(player, id)
			end)
		end
	end
	-- Cheaters can fake this event, but it only stops their own second purchase. The receipt gives the pet.
	MarketplaceService.PromptProductPurchaseFinished:Connect(function(userId, product, isPurchased)
		local player = Players:GetPlayerByUserId(userId)
		for _, id in Config.Order do
			if player and isPurchased and Config[id].Id == product and Pets.State(player, id) ~= "Owned" then
				paid[player] = paid[player] or {}
				paid[player][id] = true
			end
		end
	end)
	Remotes.BuyPet.OnServerEvent:Connect(PetService.Buy)
	Remotes.ChoosePet.OnServerEvent:Connect(PetService.Choose)
end

return PetService
