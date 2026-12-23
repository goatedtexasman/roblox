--[[
	Pets: which one follows each player. KeptService sells them.
	Saved: Pet_<id> = true once bought, PetChoice = the pet the player wants out, "" for none.
	The Pet attribute is the one that is out. Util/Pets reads it for the boosts, and the client's
	PetController draws it.
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Pets)
local Pets = require(Shared.Util.Pets)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local KeptService = require(script.Parent.KeptService)
local CarryService = require(script.Parent.CarryService)
local PlotService = require(script.Parent.PlotService)

local PetService = {}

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

function PetService.Buy(player, id)
	if isPet(id) then
		KeptService.Buy(player, Pets.Attribute(id))
	end
end

function PetService.PlayerAdded(player)
	update(player)
end

function PetService.Init()
	for n, id in Config.Order do
		KeptService.Sell(Pets.Attribute(id), {
			Item = Config[id], StandIn = -100 - n, Spare = Config.SpareBoost,
			Given = function(player)
				PetService.Choose(player, id) -- a new pet comes out at once
			end,
		})
	end
	Remotes.BuyPet.OnServerEvent:Connect(PetService.Buy)
	Remotes.ChoosePet.OnServerEvent:Connect(PetService.Choose)
end

return PetService
