-- Buying upgrades and rebirthing.
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local PlotService = require(script.Parent.PlotService)
local CarryService = require(script.Parent.CarryService)
local LootService = require(script.Parent.LootService)
local SafeService = require(script.Parent.SafeService)

local UpgradeService = {}

function UpgradeService.Buy(player, id)
	if type(id) ~= "string" or not table.find(Upgrades.Order, id) then
		return
	end
	local data = DataService.Get(player)
	local upgrade = Upgrades[id]
	if not data or data[id] >= upgrade.Max then
		return
	end
	if DataService.Spend(player, upgrade.Cost(data[id])) then
		DataService.Set(player, id, data[id] + 1)
		Remotes.Toast:FireClient(player, upgrade.Name .. " upgraded!", Color3.fromRGB(120, 255, 130))
	else
		Remotes.Toast:FireClient(player, "Not enough cash", Color3.fromRGB(255, 110, 110))
		Remotes.Sound:FireClient(player, "Error")
	end
end

function UpgradeService.Rebirth(player)
	local data = DataService.Get(player)
	if not data or not DataService.Spend(player, Upgrades.Rebirth.Cost(data.Rebirths)) then
		return
	end
	local held = CarryService.Get(player)
	if held and held.Stolen then
		CarryService.Drop(player) -- goes back to its owner
	elseif held then
		CarryService.Take(player).Model:Destroy()
	end
	LootService.ClearOwned(player)
	SafeService.ClearOwned(player)
	for _, id in Upgrades.Order do
		DataService.Set(player, id, Upgrades[id].Start)
	end
	DataService.Set(player, "Cash", 0)
	DataService.Set(player, "Rebirths", data.Rebirths + 1)
	PlotService.Reset(player)
	Remotes.Toast:FireClient(player, "REBIRTH! Everything now earns more.", Color3.fromRGB(255, 220, 90))
end

function UpgradeService.Init()
	Remotes.BuyUpgrade.OnServerEvent:Connect(UpgradeService.Buy)
	Remotes.Rebirth.OnServerEvent:Connect(UpgradeService.Rebirth)
end

return UpgradeService
