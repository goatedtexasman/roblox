--[[
	Which pet follows each player. Pets are game passes, so PassService knows who owns one; this
	picks the one that is out and tells the other services when it changes.
	  PetChoice  saved: the pet the player wants out, "" for none
	  Pet        attribute, not saved: PetChoice if they own it right now, otherwise nil
	Util/Pets reads Pet for the boosts, and the client's PetController draws it.
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Pets)
local Passes = require(Shared.Util.Passes)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CarryService = require(script.Parent.CarryService)
local PlotService = require(script.Parent.PlotService)

local PetService = {}

local function owns(player, id)
	return table.find(Config.Order, id) ~= nil and Passes.Has(player, "Pet_" .. id)
end

local function update(player)
	local data = DataService.Get(player)
	if not data then
		return
	end
	local pet = if owns(player, data.PetChoice) then data.PetChoice else nil
	if player:GetAttribute("Pet") ~= pet then
		player:SetAttribute("Pet", pet)
		CarryService.UpdateSpeed(player)
		PlotService.RefreshPet(player)
	end
end

-- id = "" sends the pet away
function PetService.Choose(player, id)
	if type(id) ~= "string" or not DataService.Get(player) or not (id == "" or owns(player, id)) then
		return
	end
	DataService.Set(player, "PetChoice", id)
	update(player)
end

function PetService.PlayerAdded(player)
	for _, id in Config.Order do
		local key = Passes.Attribute("Pet_" .. id)
		local before = player:GetAttribute(key)
		player:GetAttributeChangedSignal(key):Connect(function()
			local bought = before == "ForSale" and player:GetAttribute(key) == "Owned"
			before = player:GetAttribute(key)
			if bought then
				PetService.Choose(player, id) -- a new pet comes out at once
			else
				update(player)
			end
		end)
	end
	update(player)
end

function PetService.Init()
	Remotes.ChoosePet.OnServerEvent:Connect(PetService.Choose)
end

return PetService
